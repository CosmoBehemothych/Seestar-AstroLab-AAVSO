#!/usr/bin/env python3
"""Offline DOM preservation and shell contract tests using the actual view template.

The JavaScript harness supplies a deterministic DOM/event double and mocks only
engine presentation callbacks. This is complementary to real-browser journeys;
it does not claim browser geometry, actual integrations, or scientific math.
"""
import json
from pathlib import Path
import subprocess
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parents[1]
PWA=ROOT/"Source_and_Build/pwa_mobile_and_electron"
template=PWA/"astrolab_view_template.js"
shell=PWA/"astrolab_ux_shell.js"

class TemplateParser(HTMLParser):
    """Dependency-free parser for the actual template's balanced HTML.
    Keeps each node's own text and trailing sibling text; no browser claims."""
    void = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root={"tag":"div","attributes":{"id":"appRoot"},"text":"","children":[]}
        self.stack=[self.root]
    def handle_starttag(self,tag,attrs):
        node={"tag":tag,"attributes":dict((k,v or "") for k,v in attrs),"text":"","children":[]}
        self.stack[-1]["children"].append(node)
        if tag not in self.void:
            self.stack.append(node)
    def handle_startendtag(self,tag,attrs):
        node={"tag":tag,"attributes":dict((k,v or "") for k,v in attrs),"text":"","children":[]}
        self.stack[-1]["children"].append(node)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i]["tag"]==tag:
                del self.stack[i:]
                return
    def handle_data(self,text):
        node=self.stack[-1]
        if node["children"]:
            last=node["children"][-1]
            last["tail"]=last.get("tail","")+text
        else:
            node["text"]+=text
    def handle_comment(self,text):
        self.stack[-1]["children"].append({"tag":"#comment","attributes":{},"text":text,"children":[]})

def main():
    raw=subprocess.check_output(["node","-e",r'''
      const vm=require("vm"),fs=require("fs"),root={};
      vm.runInNewContext(fs.readFileSync(process.argv[1],"utf8"),{document:{getElementById:()=>root}});
      process.stdout.write(root.innerHTML);
    ''',str(template)],text=True)
    parser=TemplateParser();parser.feed(raw);parser.close()
    spec=parser.root
    res=subprocess.run(["node",str(Path(__file__).with_name("ux_shell_contract_harness.cjs")),str(shell)],
      input=json.dumps(spec,ensure_ascii=False),text=True,check=True)
    return res.returncode
if __name__=="__main__": raise SystemExit(main())
