#!/usr/bin/env python3
"""Read-only, portable structural/source comparison. Requires Python 3 and node; no network."""
import argparse, collections, hashlib, json, pathlib, re, subprocess
from html.parser import HTMLParser
HERE = pathlib.Path(__file__).parent
PWA = pathlib.Path("Source_and_Build/pwa_mobile_and_electron")
LOCALES = ("en","ru","es","de","fr","cs","zh","ber")
def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()
def norm(s): return " ".join(s.split())
class Dom(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.stack=[]; self.nodes=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs); row={"tag":tag,"attrs":attrs,"text":[],"parents":[x["attrs"].get("id") for x in self.stack if x["attrs"].get("id")]}
        self.nodes.append(row)
        if tag not in ("area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"):self.stack.append(row)
    def handle_startendtag(self,tag,attrs): self.handle_starttag(tag,attrs);self.handle_endtag(tag)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i]["tag"]==tag: del self.stack[i:];break
    def handle_data(self,data):
        for row in self.stack:row["text"].append(data)
def get_template(path):
    code='const fs=require("fs"),vm=require("vm"),root={innerHTML:""};vm.runInNewContext(fs.readFileSync(process.argv[1],"utf8"),{document:{getElementById:()=>root,body:root},window:{}});process.stdout.write(root.innerHTML);'
    return subprocess.check_output(["node","-e",code,str(path)],text=True,encoding="utf-8")
# Network catalogue-status approval: previous LC_REGRESSION_I18N scanner
# includes the adjacent updateAavsoCurveStatus wrapper (actual map closes at
# column zero). Retain strict historic block check; allow exactly two full
# source-line substitutions in the wrapper, while separately checking exact
# actual locale-object bytes unchanged.
CATALOG_STATUS_WRAPPER_REPLACEMENTS = (
    ('    const key={loading:"aidLoading",error:"aidNetworkError",no_data:"aidNoData",ok:"aidLoaded",partial:"aidLoaded",cached_error:"aidCached"}[status];',
     '    window.AstroLabCatalogStatus?.render();\n    const key={loading:"aidLoading",error:"aidNetworkError",no_data:"aidNoData",ok:"aidLoaded",partial:"aidLoaded",cached:"aidLoaded",cached_partial:"aidLoaded",cached_error:"aidCached"}[status];'),
    ('    const label=document.createElement("span");label.textContent=t(key)+(status==="error"?" "+t("aidRetryHelp"):"");',
     '    const label=document.createElement("span");label.textContent=status==="cached"||status==="partial"||status==="cached_partial"?"AAVSO AID: "+(status==="cached_partial"?window.AstroLabCatalogStatus.label("cached")+"; "+window.AstroLabCatalogStatus.label("partial"):window.AstroLabCatalogStatus.label(status)):t(key)+(status==="error"?" "+t("aidRetryHelp"):"");'),
)
CATALOG_STATUS_TEXT_ORIGINAL_REVIEWED_SHA="47e4a640fb5cdabcc9e56606c14f21220184773dbfc9883e9088f03ae76b8ea6"
# Owner's subsequent explicit wording approval, one Russian literal only:
# «AID (чужие наблюдения)» -> «Наблюдения AAVSO (AID)».
CATALOG_STATUS_TEXT_LABEL_APPROVED_SHA="42d29969d62cc86e5cc3c5956794401016046922f11c5c5500c11f1d21570a50"
# Latest approved presentation-only addition: 8 exact provenance/counter
# strings per locale. Historical first 16 entries remain unchanged.
CATALOG_STATUS_TEXT_APPROVED_SHA="02ea3d933b95f03da9024ee4319b65661e698a499ab0c6b35a722961fd260911"

def block_slices(engine):
    # Original source's named locale maps all terminate at their declaration indent.
    # Whole file SHA and diff complement this conservative syntactic inventory.
    result={}
    for m in re.finditer(r"(?m)^( +)const (\w*(?:I18N|7LANG|8LANG|6LANG|_PACK|PerLang|vTransformPacks)\w*)\s*=\s*\{",engine):
        close=re.search(r"(?m)^"+m[1]+r"\};\s*$",engine[m.end():])
        if close:
            body=engine[m.start():m.end()+close.end()]
            locale_keys=sorted(set(re.findall(r"(?m)^\s*[\"']?(en|ru|es|de|fr|cs|zh|ber)[\"']?\s*:",body)))
            result[m[2]]={"sha256":sha(body),"bytes":len(body.encode()),"locale_keys":locale_keys,"line":engine.count("\n",0,m.start())+1}
            if m[2]=="LC_REGRESSION_I18N":
                # The actual data-only map is precisely the prefix through its
                # column-zero close; no catalogue-status text is substituted.
                true_close=re.search(r"(?m)^\};$",body)
                if true_close:
                    result[m[2]]["actual_map_sha256"]=sha(body[:true_close.end()])
                expected=body
                for old,new in CATALOG_STATUS_WRAPPER_REPLACEMENTS:
                    if expected.count(old)!=1:
                        expected=None;break
                    expected=expected.replace(old,new,1)
                if expected is not None:
                    result[m[2]]["approved_catalog_wrapper_sha256"]=sha(expected)
            if m[2]=="UPDATE_I18N":
                # Approved change only: eight existing descriptions use actual
                # installed version instead of the obsolete literal version.
                result[m[2]]["placeholder_count"]=body.count("v{local}")
                result[m[2]]["obsolete_version_count"]=body.count("v1.6.0-alpha")
                result[m[2]]["sha256_with_local_placeholder"]=sha(body.replace("v1.6.0-alpha","v{local}"))
    return result
# Owner approved factual telescope geometry 28.12.2026 23:40 MSK.
# Every replacement is a complete old/new literal, count exactly one.
# Never transform candidate text or derive allowed values from candidate.
GEOMETRY_TEMPLATE_REPLACEMENTS = (
    ('<option value="S30">Seestar S30 (1.28°×0.72° • 1920×1080 • ≤ 13.5 mag)</option>',
     '<option value="S30">Seestar S30 (2.13°×1.20° • 1920×1080 • ≤ 13.5 mag)</option>'),
    ('<option value="S30PRO">Seestar S30PRO (2.10°×1.18° • 3840×2160 4K • ≤ 14.2 mag)</option>',
     '<option value="S30PRO">Seestar S30PRO (3.99°×2.24° • 3840×2160 4K • ≤ 14.2 mag)</option>'),
    ('<option value="S50" selected>Seestar S50 (0.78°×1.05° • 1080×1920 • ≤ 14.5 mag)</option>',
     '<option value="S50" selected>Seestar S50 (0.72°×1.28° • 1080×1920 • ≤ 14.5 mag)</option>'),
    ('<option value="S50PRO">Seestar S50PRO (1.15°×0.65° • 3840×2160 4K • ≤ 15.2 mag)</option>',
     '<option value="S50PRO">Seestar S50PRO (2.45°×1.38° • 3840×2160 4K • ≤ 15.2 mag)</option>'),
    ("FOV: 0.78°×1.05° • 1080×1920 (2.39″/px) • Лимит: ≤14.5 mag • Выдержка: 10–20 с",
     "FOV: 0.72°×1.28° • 1080×1920 (2.39″/px) • Лимит: ≤14.5 mag • Выдержка: 10–20 с"),
    ('<rect id="dssFovRect" x="115" y="96" width="111" height="149" />',
     '<rect id="dssFovRect" x="119" y="79" width="102" height="181" />'),
)
GEOMETRY_NOTES_REPLACEMENTS = (
    ("Широкое поле 1.28°×0.72°, разрешение 1920×1080 (2.40″/px), лимит ≤ 13.5 mag, выдержка 10–20 с",
     "Широкое поле 2.13°×1.20°, разрешение 1920×1080 (3.99″/px), лимит ≤ 13.5 mag, выдержка 10–20 с"),
    ("Сверхширокое поле 4K 2.10°×1.18°, разрешение 3840×2160 (1.97″/px), лимит ≤ 14.2 mag, выдержка 10–30 с",
     "Сверхширокое поле 4K 3.99°×2.24°, разрешение 3840×2160 (3.74″/px), лимит ≤ 14.2 mag, выдержка 10–30 с"),
    ("Апертура 50 мм, поле 0.78°×1.05°, разрешение 1080×1920 (2.39″/px), лимит ≤ 14.5 mag, выдержка 10–20 с",
     "Апертура 50 мм, поле 0.72°×1.28°, разрешение 1080×1920 (2.39″/px), лимит ≤ 14.5 mag, выдержка 10–20 с"),
    ("Флагман 50 мм 4K, поле 1.15°×0.65°, разрешение 3840×2160 (1.08″/px), лимит ≤ 15.2 mag, выдержка 10–30 с",
     "Флагман 50 мм 4K, поле 2.45°×1.38°, разрешение 3840×2160 (2.30″/px), лимит ≤ 15.2 mag, выдержка 10–30 с"),
    ("Wide field 2.40°×1.35° (1080p) — ideal for bright variables (≤13.5m) with abundant VSP comparison stars.",
     "Wide field 2.13°×1.20° (1080p) — ideal for bright variables (≤13.5m) with abundant VSP comparison stars."),
    ("Wide 4K field 2.10°×1.18° — high angular resolution (1.97″/px) for crowded variable star fields up to 14.2m.",
     "Wide 4K field 3.99°×2.24° — 3.74″/px sampling for crowded variable star fields up to 14.2m."),
    ("Classic apochromatic triplet 0.78°×1.05° — primary photometry instrument up to 14.5m.",
     "Classic apochromatic triplet 0.72°×1.28° — primary photometry instrument up to 14.5m."),
    ("High-sensitivity 4K apochromatic triplet 1.15°×0.65° (1.08″/px) — deep photometry of cataclysmics & exoplanets up to 15.2m.",
     "High-sensitivity 4K apochromatic triplet 2.45°×1.38° (2.30″/px) — photometry of cataclysmics & exoplanets up to 15.2m."),
)
def geometry_template(template):
    for old,new in GEOMETRY_TEMPLATE_REPLACEMENTS:
        if template.count(old)!=1: raise ValueError("Approved geometry replacement baseline not unique: "+old)
        template=template.replace(old,new,1)
    return template
def verify_geometry_notes(base_repo,candidate_repo,verified_old_counts=None):
    old=(base_repo/PWA/"astrolab_engine_bridge.js").read_text(encoding="utf-8") if base_repo is not None else None
    if old is None and verified_old_counts != [1]*len(GEOMETRY_NOTES_REPLACEMENTS):
        return ["Frozen geometry baseline does not attest exact original note counts"]
    new=(candidate_repo/PWA/"astrolab_engine_bridge.js").read_text(encoding="utf-8")
    errors=[]
    for i,(before,after) in enumerate(GEOMETRY_NOTES_REPLACEMENTS):
        old_count=old.count(before) if old is not None else verified_old_counts[i]
        if old_count!=1 or new.count(after)!=1 or before in new:
            errors.append("Approved geometry note replacement mismatch: "+before)
    # Scope geometry texts use compact single-line object. Check every
    # supported source locale and the count of exact new localization entries.
    m=re.search(r"const SCOPE_GEOMETRY_TEXT = (\{[^\n]*\});",new)
    try: packs=json.loads(m[1]) if m else {}
    except (ValueError,TypeError):packs={}
    if set(packs)!=set(LOCALES) or any(not isinstance(v,list) or len(v)!=3 or "{fov}" not in v[0] or "{mag}" not in v[0] for v in packs.values()):
        errors.append("SCOPE_GEOMETRY_TEXT must contain all 8 locales with 3 new notice strings each")
    if not errors:print("Approved geometry: exact 6 mounted-template replacements, 8 exact scope note replacements, 8-locale VSP notices")
    return errors
# Owner-approved alpha.9 item #3: swap the exact original FITS and Lab
# button HTML once, preserving all attributes, text, controls and parents.
A9_MODE_LAB="<button type=\"button\" class=\"astrolab-mode-btn\" id=\"btnModeLabOnly\" data-mode=\"lab\" role=\"tab\" aria-selected=\"false\" data-i18n=\"modeLabOnly\">🔬 Только лаборатория</button>"
A9_MODE_FITS="<button type=\"button\" class=\"astrolab-mode-btn pro-fits-tab-btn\" id=\"btnModeProFits\" data-mode=\"pro_fits\" role=\"tab\" aria-selected=\"false\" data-i18n=\"modeProFits\">🛰️ PRO: FITS-фотометрия</button>"
def alpha9_mode_template(template):
    before=A9_MODE_LAB+A9_MODE_FITS
    if template.count(before)!=1:
        raise ValueError("Approved mode tab reorder baseline not unique")
    return template.replace(before,A9_MODE_FITS+A9_MODE_LAB,1)
def scan(repo, expected_geometry=False, expected_a9_mode_order=False):
    p=repo/PWA
    template=get_template(p/"astrolab_view_template.js")
    if expected_geometry:template=geometry_template(template)
    if expected_a9_mode_order:template=alpha9_mode_template(template)
    dom=Dom();dom.feed(template)
    engine=(p/"astrolab_engine_bridge.js").read_text(encoding="utf-8")
    ids=collections.Counter()
    controls=[];dialogs=[];links=[];images=[]; all_text=[]
    for row in dom.nodes:
        tag,a,body=row["tag"],row["attrs"],norm(" ".join(row["text"]))
        id=a.get("id")
        if id:ids[id]+=1
        if tag in {"a","button","input","select","textarea","summary","option"} or a.get("role") in {"button","tab","checkbox","switch","menuitem"} or "onclick" in a or ("tabindex" in a and a["tabindex"]!="-1"):
            controls.append({"tag":tag,"id":id,"text":body,"attrs":{k:v for k,v in a.items() if k not in {"style","class"} and not (v or "").startswith("data:")},"parent_ids":row["parents"]})
        if a.get("role")=="dialog" or (tag in {"div","aside","section"} and id and re.search("Modal$|Popover$",id)):dialogs.append({"id":id,"text_sha256":sha(body),"text_len":len(body)})
        if tag=="a": links.append({"id":id,"text":body,"href":a.get("href")})
        if tag=="img":
            src=a.get("src","")
            images.append({"id":id,"alt":a.get("alt"),"source":src if not src.startswith("data:") else "embedded:"+sha(src)})
        if body and id:all_text.append({"id":id,"sha256":sha(body),"length":len(body)})
    assets={f.relative_to(p).as_posix():{"sha256":sha(f.read_bytes()),"bytes":f.stat().st_size,"engine_references":engine.count(f.name),"template_references":template.count(f.name)} for f in sorted((p/"assets").iterdir()) if f.is_file()}
    dyn=collections.defaultdict(list)
    for pattern in [r"""\.id\s*=\s*['"]([\w:.-]+)['"]""",r"""\b(?:id|id\\)\s*=\s*(?:\\?["'])([\w:.-]+)(?:\\?["'])""",r"""\.setAttribute\(\s*['"]id['"]\s*,\s*['"]([\w:.-]+)['"]"""]:
        for m in re.finditer(pattern,engine):dyn[m[1]].append(engine.count("\n",0,m.start())+1)
    # Pattern catalogue includes ID templates and anonymous event-bound controls; manual inspection required.
    creations=[{"line":engine.count("\n",0,m.start())+1,"expression":m[0]} for m in re.finditer(r"""\bcreateElement\(\s*['"](?:button|input|select|a|textarea)['"]\s*\)|<button\b|<input\b|<select\b|<a\s""",engine)]
    return {"template_sha256":sha(template),"file_sha256":{f.name:sha(f.read_bytes()) for f in sorted(p.iterdir()) if f.is_file()},
        "tag_counts":dict(collections.Counter(r["tag"] for r in dom.nodes)),"ids":dict(ids),"controls":controls,"dialogs":dialogs,"links":links,
        "embedded_images":images,"id_text_hashes":all_text,"assets":assets,
        "locale_blocks":block_slices(engine),"dynamic_literal_ids":dict(dyn),"dynamic_control_sites":creations,
        "engine_urls":sorted(set(re.findall(r"https?://[^\s'\"<>\x60\\]+",engine)))}
def verified_frozen_geometry(baseline_path, fixture_path):
    """Apply data-only, exact previously approved baseline geometry and tab-order changes."""
    raw=fixture_path.read_bytes()
    if sha(raw)!="59eedcae6783a5d8c45cd3e830ffadf1987b41dcaa8b3bf8d381cb63359b8e2c":
        raise ValueError("Frozen geometry fixture checksum mismatch")
    f=json.loads(raw);base_raw=baseline_path.read_bytes()
    if sha(base_raw)!=f["source_baseline_sha256"]:raise ValueError("Unmodified original inventory checksum mismatch")
    baseline=json.loads(base_raw)
    if baseline["template_sha256"]!=f["original_template_sha256"] or baseline["file_sha256"]["astrolab_engine_bridge.js"]!=f["original_engine_source_sha256"] or baseline["file_sha256"]["astrolab_view_template.js"]!=f["original_template_source_sha256"]:
        raise ValueError("Frozen original source identity mismatch")
    if f["approved_replacements"]!={"template_geometry":6,"mode_order":1} or f["geometry_note_old_literal_counts"]!=[1]*8 or set(f["indexed_replacements"])!={"controls","id_text_hashes"}:
        raise ValueError("Frozen approved baseline scope mismatch")
    for key,expected_count in (("controls",7),("id_text_hashes",12)):
        rows=f["indexed_replacements"][key]
        if len(rows)!=expected_count or len({r["index"] for r in rows})!=expected_count:raise ValueError("Frozen adjustment count mismatch")
        for r in rows:
            i=r["index"]
            if baseline[key][i]!=r["old"]:raise ValueError("Frozen original row mismatch")
            baseline[key][i]=r["new"]
    baseline["template_sha256"]=f["adjusted_template_sha256"]
    metadata=f["reviewed_locale_metadata"]
    if set(metadata)!={"LC_REGRESSION_I18N"}:raise ValueError("Frozen locale metadata scope mismatch")
    old=metadata["LC_REGRESSION_I18N"]; block=baseline["locale_blocks"]["LC_REGRESSION_I18N"]
    if set(old)!={"original_block_sha256","actual_map_sha256","approved_catalog_wrapper_sha256"} or old["original_block_sha256"]!=block["sha256"]:
        raise ValueError("Frozen reviewed locale original identity mismatch")
    for k in ("actual_map_sha256","approved_catalog_wrapper_sha256"):
        if not re.fullmatch(r"[a-f0-9]{64}",old[k]):raise ValueError("Invalid frozen locale metadata hash")
        block[k]=old[k]
    return baseline,f["geometry_note_old_literal_counts"]

def compare(base,new):
    defects=[]
    if base["template_sha256"]!=new["template_sha256"]:defects.append("Original rendered template bytes changed")
    for k in ("ids","controls","dialogs","links","embedded_images","id_text_hashes"):
        if base[k]!=new[k]:defects.append("Original template inventory changed: "+k)
    for name,value in base["assets"].items():
        if new["assets"].get(name,{}).get("sha256")!=value["sha256"]:defects.append("Original asset altered/missing: "+name)
    for name,value in base["locale_blocks"].items():
        actual=new["locale_blocks"].get(name,{})
        if actual.get("sha256")==value["sha256"]:continue
        if name=="UPDATE_I18N" and (
            value.get("obsolete_version_count")==8 and value.get("placeholder_count")==0
            and actual.get("obsolete_version_count")==0 and actual.get("placeholder_count")==8
            and actual.get("sha256")==value.get("sha256_with_local_placeholder")
        ):
            print("Approved UPDATE_I18N change: exactly eight old v1.6.0-alpha literals replaced by v{local}; all other block content unchanged")
            continue
        if name=="LC_REGRESSION_I18N" and (
            value.get("actual_map_sha256") is not None
            and actual.get("actual_map_sha256")==value.get("actual_map_sha256")
            and actual.get("sha256")==value.get("approved_catalog_wrapper_sha256")
        ):
            print("Approved catalogue status wrapper change: exact two line replacements; true LC_REGRESSION_I18N map bytes unchanged")
            continue
        # Owner approved the native legacy-file import as a *local archive* operation.
        # Exactly three existing DUP_FILTER strings per locale change from asserted
        # submission to local import, and exactly three import error/skip/mirror
        # strings are added per locale. The Czech override has one equivalent
        # button-caption change. No other original strings or maps are waived.
        approved_local_archive = {
            "DUP_FILTER_I18N": ("a78a159c2101b56296f62d715417c2a582b0371d2e0b2c7c95a7a12e6e1e4296", "62617577b2c684d5e50deb628344d316743c84e655db91eb5ab322bfaa9d2a3e"),
            "extraPerLang": ("15017994074d0bdf247a114f9bfc7a3d2ef79190fb6ea2ba3ed7d3a719eda2b4", "dc962cd4653806029995050980b32cf247d8c7ad99b9ad63d00111502c1b4541"),
        }
        if (name in approved_local_archive and
            (value["sha256"], actual.get("sha256")) == approved_local_archive[name]
            and set(value.get("locale_keys", [])) == set(actual.get("locale_keys", [])) == set(LOCALES)):
            print("Approved native local archive wording: exact reviewed before/after block "+name)
            continue
        defects.append("Original locale block altered/missing (requires explicit review): "+name)
    for name in base["dynamic_literal_ids"]:
        if name=="btnProPrivateWebObsPreview":
            if name in new["dynamic_literal_ids"]:defects.append("Public release must remove the owner-only private preview control")
            else:print("Approved public release removal: btnProPrivateWebObsPreview (owner-only diagnostic bypass)")
            continue
        if name not in new["dynamic_literal_ids"]:defects.append("Original dynamic literal ID missing from engine: "+name)
    return defects
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("repo",type=pathlib.Path);p.add_argument("--out",type=pathlib.Path);p.add_argument("--compare",type=pathlib.Path);p.add_argument("--geometry-base",type=pathlib.Path,help="Exact unmodified baseline checkout for approved deterministic geometry replacements");p.add_argument("--approved-geometry-fixture",type=pathlib.Path,help="Verified frozen original-baseline adjustment data; no historical executable source needed");p.add_argument("--require-approved-new-locales",action="store_true",help="Require both owner-approved TG→V restriction and upper-limit maps in all eight locales");p.add_argument("--approved-a9-mode-order",action="store_true",help="Require exact user-approved #3 mode-button reordering on immutable geometry baseline; all other template content remains exact");args=p.parse_args()
    inventory=scan(args.repo)
    if args.out:args.out.write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Template: {len(inventory['ids'])} distinct IDs; {len(inventory['controls'])} controls/options; {len(inventory['dialogs'])} dialogs/popovers; {len(inventory['assets'])} assets; {len(inventory['locale_blocks'])} locale/text-map declarations; {len(inventory['dynamic_literal_ids'])} literal injected IDs; {len(inventory['dynamic_control_sites'])} dynamic HTML/creation sites")
    defects=[]
    if args.compare:
        baseline=json.loads(args.compare.read_text())
        if args.geometry_base and args.approved_geometry_fixture: defects.append("Use either original source or frozen geometry data, not both")
        if args.approved_geometry_fixture:
            if not args.approved_a9_mode_order: defects.append("Frozen approved geometry includes the reviewed mode order; require its flag")
            baseline,old_counts=verified_frozen_geometry(args.compare,args.approved_geometry_fixture)
            defects.extend(verify_geometry_notes(None,args.repo,old_counts))
        elif args.geometry_base:
            clean=scan(args.geometry_base)
            if clean["file_sha256"]!=baseline["file_sha256"] or clean["template_sha256"]!=baseline["template_sha256"]:
                defects.append("Geometry baseline checkout does not match original immutable file hashes")
            else:
                baseline=scan(args.geometry_base,expected_geometry=True,expected_a9_mode_order=args.approved_a9_mode_order)
                if args.approved_a9_mode_order:
                    print("Approved alpha.9 mode order: original FITS and Lab button bytes swapped exactly once")
                defects.extend(verify_geometry_notes(args.geometry_base,args.repo))
        defects.extend(compare(baseline,inventory))
    elif args.geometry_base or args.approved_geometry_fixture:
        defects.append("Geometry exception requires immutable --compare baseline.json")
    if args.approved_a9_mode_order and not (args.compare and (args.geometry_base or args.approved_geometry_fixture)):
        defects.append("Approved alpha.9 mode order requires immutable --compare and --geometry-base")
    if args.require_approved_new_locales:
        for name in ("vTransformPacks","UPPER_LIMIT_I18N"):
            if set(inventory["locale_blocks"].get(name,{}).get("locale_keys",[]))!=set(LOCALES):
                defects.append("Approved additive map lacks eight original locales: "+name)
        engine=(args.repo/"Source_and_Build/pwa_mobile_and_electron/astrolab_engine_bridge.js").read_text(encoding="utf-8")
        scope=re.search(r"const LC_LAYER_SCOPE_TEXT = (\{[^\n]*\});",engine)
        try:
            scope_pack=json.loads(scope.group(1)) if scope else {}
            assert set(scope_pack)==set(LOCALES) and all(len(v)==8 and "{n}" in v[6] and "{used}" in v[6] for v in scope_pack.values())
        except (AssertionError,ValueError,TypeError):
            defects.append("Approved selected-layer notice must contain eight languages and both counts")
        catalog=re.search(r"const CATALOG_STATUS_TEXT = (\{[^\n]*\});",engine)
        if not catalog and "AstroLabCatalogStatus?.render();" in engine: 
            defects.append("New catalogue-status wrapper missing its reviewed locale map")
        if catalog:
            try:
                cp=json.loads(catalog.group(1))
                assert set(cp)==set(LOCALES)
                assert all(isinstance(v,list) and len(v)==24 and all(isinstance(x,str) and x.strip() for x in v) for v in cp.values())
                assert sha(catalog.group(1))==CATALOG_STATUS_TEXT_APPROVED_SHA
                # Verify old 16 entries in original order and byte-canonical JSON
                # independently of the newly reviewed full hash.
                original=json.dumps({k:v[:16] for k,v in cp.items()},ensure_ascii=False,separators=(",",":"))
                assert sha(original)==CATALOG_STATUS_TEXT_LABEL_APPROVED_SHA
                print("Approved catalogue status map: original reviewed 8 × 16 labels intact; exactly reviewed 8 × 8 additional provenance/counter labels")
            except (AssertionError,ValueError,TypeError):
                defects.append("Approved catalogue status map differs from reviewed original 8×16 plus additive 8×8 content")
        # Exact owner-approved display-only copy for a current FITS result
        # with known positive frame count and exactly zero measured frames.
        empty_copy=re.search(r"const FITS_NO_MEASUREMENT_COPY = (\{[^\n]*\});",engine)
        try:
            ep=json.loads(empty_copy.group(1)) if empty_copy else {}
            assert set(ep)==set(LOCALES)
            assert all(len(v)==2 and "{n}" in v[0] and v[1].strip() for v in ep.values())
            assert sha(empty_copy.group(1))=="f6735c85f9805952deeea2afe37234823c94200669b27f1678e0757b98c61a7a"
            print("Approved FITS processed-empty copy: exactly reviewed 8 languages, original controls intact")
        except (AssertionError,ValueError,TypeError):
            defects.append("Approved FITS processed-empty copy missing or changed")
        for id in ("btnProResetToTG","proFitsVTransformRestriction","lcAnalysisLayerScope"):
            if id not in inventory["dynamic_literal_ids"]:defects.append("Approved new control missing: "+id)
    if args.compare or args.require_approved_new_locales:
        print("\n".join(defects) or "Original structural and locale inventory unchanged")
        raise SystemExit(bool(defects))
