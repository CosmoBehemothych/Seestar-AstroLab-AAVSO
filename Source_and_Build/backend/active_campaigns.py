"""Read-only AAVSO active photometry campaigns; exact VSX target identity.

Official current campaign search returns HTML, not the retired notices JSON.
No arbitrary URL following, title-derived star guessing, or secret use.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from html.parser import HTMLParser
import json
import math
import re
from urllib.parse import parse_qs, urlencode, urlsplit

OFFICIAL_URL = 'https://apps.aavso.org/v2/campaigns/'
ACTIVE_URL = 'https://apps.aavso.org/v2/campaigns/search?state=Active'
VSX_API = 'https://vsx.aavso.org/index.php'
MAX_PAGES = 5
MAX_DETAILS = 20
MAX_TARGETS = 25
MAX_WORKERS = 6


def clean_text(parts):
    return ' '.join(''.join(parts).split())


class CampaignPage(HTMLParser):
    """Capture structured HTML tables, target links, labeled detail paragraphs."""
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.links = []
        self.paragraphs = {}
        self.active_dates = ""
        self._table = self._row = self._cell = self._paragraph = None
        self._anchor = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'table' and self._table is None:
            self._table = {'id': attrs.get('id', ''), 'rows': []}
        elif tag == 'tr' and self._table is not None:
            self._row = []
        elif tag in ('td', 'th') and self._row is not None:
            self._cell = {'header': tag == 'th', 'parts': [], 'links': [], 'span': attrs.get('colspan', '1')}
        elif tag == 'a':
            self._anchor = {'href': attrs.get('href', ''), 'parts': []}
        elif tag == 'p':
            self._paragraph = [attrs.get('id','').lower(), []]
        if tag in ('br', 'p', 'div') and self._cell is not None:
            self._cell['parts'].append(' ')

    def handle_data(self, data):
        if self._cell is not None:
            self._cell['parts'].append(data)
        if self._anchor is not None:
            self._anchor['parts'].append(data)
        if self._paragraph is not None:
            self._paragraph[1].append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self._anchor is not None:
            link = {'href': self._anchor['href'], 'text': clean_text(self._anchor['parts'])}
            self.links.append(link)
            if self._cell is not None:
                self._cell['links'].append(link)
            self._anchor = None
        elif tag in ('td', 'th') and self._cell is not None:
            self._cell['text'] = clean_text(self._cell.pop('parts'))
            self._row.append(self._cell)
            self._cell = None
        elif tag == 'tr' and self._row is not None:
            self._table['rows'].append(self._row)
            self._row = None
        elif tag == 'table' and self._table is not None:
            self.tables.append(self._table)
            self._table = None
        elif tag == 'p' and self._paragraph is not None:
            key, parts = self._paragraph
            text=clean_text(parts)
            if key.startswith('detail-'):
                self.paragraphs[key] = text
            if text.startswith('Active Dates:'):
                self.active_dates=text[len('Active Dates:'):].strip()
            self._paragraph = None


def table_rows(page, required, table_id=None):
    """Find one table whose explicit header matches; refuse schema drift."""
    matches = []
    for table in page.tables:
        if table_id is not None and table['id'] != table_id:
            continue
        for i, row in enumerate(table['rows']):
            if row and all(cell['header'] for cell in row):
                names = [cell['text'].lower() for cell in row]
                if len(names) == len(set(names)) and required <= set(names):
                    matches.append((names, table['rows'][i+1:]))
                break
    if len(matches) != 1:
        raise ValueError('AAVSO campaign table schema unavailable or ambiguous')
    names, rows = matches[0]
    result = []
    rejected = 0
    for row in rows:
        if len(row) == 1 and row[0]['text'].strip().lower() in ('no results found', 'no campaigns found', 'no targets found', 'no data available'):
            continue
        if len(row) != len(names) or any(cell['header'] for cell in row):
            rejected += 1
            continue
        result.append(dict(zip(names, row)))
    return result, rejected


def utc_date(text):
    m = re.fullmatch(r'(\d{4}-\d{2}-\d{2})(?:\s*\(UTC\))?', text, re.I)
    if not m:
        raise ValueError('Missing or invalid campaign UTC date')
    return date.fromisoformat(m.group(1))


def photometry_requested(value):
    return bool(re.search(r'(?<![A-Za-z])photometry(?![A-Za-z])', value, re.I))


def campaign_number(href):
    p = urlsplit(href)
    if (p.netloc and (p.scheme != 'https' or p.hostname != 'apps.aavso.org' or p.port not in (None, 443)
                      or p.username or p.password)) or (p.scheme and not p.netloc):
        return None
    if p.query or p.fragment:
        return None
    m = re.fullmatch(r'/v2/campaigns/(\d{1,8})/?', p.path)
    return m.group(1) if m else None


def target_oid(href):
    p = urlsplit(href)
    if p.scheme != 'https' or p.hostname != 'vsx.aavso.org' or p.username or p.password or p.port not in (None,443) or p.path != '/index.php':
        return None
    q = parse_qs(p.query)
    oid = q.get('oid', [])
    if q.get('view') != ['detail.top'] or len(oid) != 1 or not re.fullmatch(r'\d{1,12}', oid[0]):
        return None
    return oid[0]


def parse_active_list(html, today):
    page = CampaignPage(html)
    rows, rejected = table_rows(page, {'#','title','status','start date','end date','requested data types'}, 'table')
    campaigns = []
    for row in rows:
        if row['status']['text'].strip().lower() != 'active':
            continue
        requested = row['requested data types']['text']
        if not photometry_requested(requested):
            continue
        try:
            start = utc_date(row['start date']['text'])
            end_text = row['end date']['text'].strip()
            end = None if end_text.lower() == 'ongoing' else utc_date(end_text)
            if start > today or (end is not None and today > end):
                continue
            num = row['#']['text']
            links = [link for link in row['title']['links'] if campaign_number(link['href']) == num]
            if not re.fullmatch(r'\d{1,8}', num) or len(links) != 1 or not links[0]['text']:
                raise ValueError('Missing exact active campaign link')
            campaigns.append({'number':num,'title':links[0]['text'],'published':'',
                              'campaignStart':start.isoformat(),'campaignEnd':end.isoformat() if end is not None else None,
                              'requestedDataTypes':requested,'campaignUrl':OFFICIAL_URL+num})
        except (ValueError,TypeError):
            rejected += 1
    pages = {1}
    for link in page.links:
        try:
            p=urlsplit(link['href']);q=parse_qs(p.query)
            if p.scheme or p.netloc or p.path not in ('','/v2/campaigns/search') or q.get('state') != ['Active']:
                continue
            n=q.get('page',[])
            if len(n)==1 and re.fullmatch(r'\d{1,5}',n[0]) and int(n[0])>=1:
                pages.add(int(n[0]))
        except ValueError:
            continue
    return campaigns, pages, rejected


def parse_detail(html, campaign):
    page=CampaignPage(html)
    types=page.paragraphs.get('detail-requested data types')
    if not types:
        raise ValueError('Campaign detail lacks requested data types')
    if not photometry_requested(types):
        # List and detail disagree; do not silently mark spectroscopy as photometry.
        raise ValueError('Campaign detail no longer requests photometry')
    if page.active_dates:
        # The list supplies machine-readable UTC dates; verify the detail's
        # human-readable dates as a consistency check when provided.
        def human_date(value):
            value=value.replace('.','').replace('Sept ','Sep ').strip()
            for fmt in ('%b %d, %Y','%B %d, %Y','%Y-%m-%d'):
                try:return datetime.strptime(value,fmt).date().isoformat()
                except ValueError:pass
            raise ValueError('Unrecognized detail active date')
        pair=re.split(r'\s+[–—-]\s+',page.active_dates)
        if len(pair)!=2:
            raise ValueError('Unrecognized detail active date range')
        detail_end=None if pair[1].strip().lower() in ('none','ongoing') else human_date(pair[1])
        if human_date(pair[0])!=campaign['campaignStart'] or detail_end!=campaign['campaignEnd']:
            raise ValueError('Campaign detail dates differ from active listing')
    rows,rejected=table_rows(page,{'name','magnitude','variability type','photometry notes','spectroscopy notes'})
    filters=page.paragraphs.get('detail-photometry filters','')
    targets=[]
    for row in rows:
        notes=row['photometry notes']['text']
        if notes.strip().lower()=='not requested':
            continue
        names=row['name']['links']
        valid=[]
        for link in names:
            try:
                oid=target_oid(link['href'])
                if oid and link['text']:
                    valid.append((link['text'],oid))
            except ValueError:
                continue
        if len(valid)!=1:
            rejected+=1
            continue
        name,oid=valid[0]
        targets.append({'name':name,'oid':oid,'campaign':campaign,'requestedDataTypes':types,
                        'requestedPhotometryFilters':filters,'photometryNotes':notes})
    return targets,rejected


def parse_catalog_object(text, target):
    """Verify official target OID against the exact named VSX object response."""
    result=json.loads(text)
    obj=result.get('VSXObject') if isinstance(result,dict) else None
    if not isinstance(obj,dict) or str(obj.get('OID','')) != target['oid']:
        raise ValueError('Campaign target VSX OID mismatch')
    if not isinstance(obj.get('Name'),str) or not obj['Name'].strip():
        raise ValueError('Campaign target VSX object has no canonical name')
    ra,dec=obj.get('RA2000'),obj.get('Declination2000')
    if isinstance(ra,bool) or isinstance(dec,bool):
        raise ValueError('Invalid VSX coordinate')
    ra,dec=float(ra),float(dec)
    if not math.isfinite(ra) or not math.isfinite(dec) or not 0<=ra<=360 or not -90<=dec<=90:
        raise ValueError('Invalid VSX coordinate')
    campaign=target['campaign']; num=campaign['number']; name=obj['Name'].strip()
    bright=obj.get('MaxMag');faint=obj.get('MinMag')
    # Catalog reports passband with each extreme. Do not mix bands or assume
    # an upper limit is a measured endpoint. Same-band numeric pairs only.
    def band_magnitude(value):
        match=re.fullmatch(r'([+-]?\d+(?:\.\d+)?)\s+([A-Za-z][A-Za-z0-9]*)',str(value or '').strip())
        return (float(match.group(1)),match.group(2).upper()) if match else None
    a,b=band_magnitude(bright),band_magnitude(faint)
    if a and b and a[1]==b[1] and math.isfinite(a[0]) and math.isfinite(b[0]):
        bright_mag,faint_mag=sorted((a[0],b[0]));mag_range=f'{bright} - {faint}'
    else:
        bright_mag=faint_mag=None
        mag_range=f'{bright} / {faint}' if bright and faint else 'Unknown'
    comment='AAVSO active campaign. Follow its requested filters; Seestar TG may not satisfy them.'
    return {'star':name,'alias':f'Campaign #{num}','type':obj.get('VariabilityType') or 'Variable',
            'auid':str(obj.get('AUID') or ''),'con':str(obj.get('Constellation') or 'AAVSO'),
            'ra':ra,'dec':dec,'magRange':mag_range,'brightMag':bright_mag,'faintMag':faint_mag,'chart':'','kname':'','kmag':'',
            'priority':f'LIVE Campaign #{num}','desc':campaign['title'],'comment':comment,
            'isLiveCampaign':True,'noticeNumber':num,'published':campaign['published'],
            'campaignUrl':campaign['campaignUrl'],'campaignStart':campaign['campaignStart'],
            'campaignEnd':campaign['campaignEnd'],'requestedDataTypes':target['requestedDataTypes'],
            'requestedPhotometryFilters':target['requestedPhotometryFilters'],'photometryNotes':target['photometryNotes'],
            'vsxOid':target['oid']}


def fetch_active_campaigns(fetch_text, today, max_stars=25, resolve_targets=True):
    """Bounded read-only fetches; partial results never masquerade as complete.

    fetch_text is an injected verified HTTPS client with per-request/global limits.
    Up to 5 list pages, 20 detail pages, and 25 exact VSX lookups; at most 6 concurrent.
    """
    max_stars=max(1,min(MAX_TARGETS,int(max_stars or MAX_TARGETS)))
    errors=[]; notices=[]; targets=[]; rejected=0; truncated=False
    def parallel(items, func):
        def safe(item):
            try:return func(item),None
            except Exception as exc:return None,f'{type(exc).__name__}: {exc}'
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            return list(pool.map(safe,items))
    try:
        first=fetch_text(ACTIVE_URL)
        c,pages,rejected=parse_active_list(first,today)
    except Exception as exc:
        return {'ok':False,'networkStatus':'error','noticesCount':0,'notices':[],'targets':[],
                'error':f'Active campaign list unavailable: {type(exc).__name__}: {exc}',
                'rejectedCampaignCount':0,'truncated':False}
    all_campaigns=list(c)
    # Pagination links may show only adjacent pages; follow discovered page numbers
    # within the hard page cap and never follow service-supplied arbitrary URLs.
    visited={1}
    while True:
        eligible=sorted(n for n in pages-visited if n<=MAX_PAGES)
        if not eligible:break
        visited.update(eligible)
        for value,err in parallel(eligible, lambda n:parse_active_list(fetch_text(ACTIVE_URL+'&page='+str(n)),today)):
            if err:errors.append(err);truncated=True;continue
            rows,new_pages,bad=value;all_campaigns.extend(rows);pages.update(new_pages);rejected+=bad
    if any(n>MAX_PAGES for n in pages):truncated=True
    unique={c['number']:c for c in all_campaigns}
    all_campaigns=sorted(unique.values(),key=lambda x:(x['campaignStart'],int(x['number'])),reverse=True)
    if len(all_campaigns)>MAX_DETAILS:truncated=True
    notices=all_campaigns[:MAX_DETAILS]
    if rejected:errors.append(f'{rejected} malformed campaign/target rows excluded')
    if not resolve_targets:
        return {'ok':bool(notices) or not errors,'networkStatus':('partial' if errors and notices else 'error' if errors else 'ok'),'noticesCount':len(notices),'notices':notices,'targets':[],
                'error':'; '.join(errors),'rejectedCampaignCount':rejected,'truncated':truncated}
    exact_targets=[]; verified_details=0; unique_targets={}; attempted=set()
    # Fetch details and immediately verify their exact targets in bounded batches.
    # This preserves early verified targets even when older campaign pages or VSX
    # requests time out, and never fetches older details after the lookup cap.
    batch_size=min(MAX_WORKERS,max_stars)
    for offset in range(0,len(notices),batch_size):
        batch=notices[offset:offset+batch_size]
        for value,err in parallel(batch,lambda c:parse_detail(fetch_text(c['campaignUrl']),c)):
            if err:errors.append(err);truncated=True;continue
            rows,bad=value;verified_details+=1;exact_targets.extend(rows);rejected+=bad
            if bad:errors.append(f'{bad} missing or ambiguous exact target links excluded')
            # Keep latest active campaign per exact VSX OID, never duplicate stars.
            for target in rows:unique_targets.setdefault(target['oid'],target)
        candidates=[target for oid,target in unique_targets.items() if oid not in attempted]
        remaining=max_stars-len(attempted)
        if len(candidates)>remaining:truncated=True
        selected=candidates[:remaining]
        attempted.update(target['oid'] for target in selected)
        for value,err in parallel(selected,lambda x:parse_catalog_object(
            fetch_text(VSX_API+'?'+urlencode({'view':'api.object','ident':x['name'],'format':'json'})),x)):
            if err:errors.append(err);rejected+=1;truncated=True;continue
            targets.append(value)
        if len(attempted)>=max_stars:
            if offset+len(batch)<len(notices):truncated=True
            break
    # An empty validated list can be success. A list with campaigns but no validated
    # targets due solely to outages/schema failures must not erase a good cache.
    success=bool(targets) or not errors or (bool(notices) and verified_details>0 and not exact_targets and not rejected)
    return {'ok':success,'networkStatus':('partial' if errors and success else 'error' if errors else 'ok'),
            'noticesCount':len(notices),'notices':notices,'targets':targets,'error':'; '.join(errors),
            'rejectedCampaignCount':rejected,'truncated':truncated}
