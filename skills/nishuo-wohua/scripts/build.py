#!/usr/bin/env python3
"""Build one offline story map from a local JSON storyboard and original artwork."""
import argparse
import base64
import html
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def nonempty(value):
    return isinstance(value,str) and bool(value.strip())

def numbers(a,n):
    return isinstance(a,list) and len(a)==n and all(type(i) in (float,int) and math.isfinite(i) for i in a)

def validate(d):
    for k in ("title","intro","art","alt"):
        check(nonempty(d.get(k)), "Missing " + k)
    check(numbers(d.get("size"),2) and min(d["size"])>0, "Provide [width,height] in artwork units")
    w,h = d["size"]
    check(isinstance(d.get("stops"),list) and d["stops"], "No stops")
    if 'lang' in d:
        check(nonempty(d['lang']), 'Speech lang must be a language tag')
    seen = set()
    for i,s in enumerate(d['stops'],1):
        prefix = f'Stop {i}: '
        for k in ("name","story","note","cue"):
            check(nonempty(s.get(k)),prefix+"missing "+k)
        check(numbers(s.get("at"),2),prefix+"missing label center [x,y]")
        x,y = s["at"]
        check(0<x<w and 0<y<h and (x,y) not in seen,prefix+"duplicate/outside label")
        seen.add((x,y))
        check(numbers(s.get("focus"),3),prefix+"missing [centerX,centerY,span]")
        cx,cy,span=s["focus"]
        check(0<=cx<=w and 0<=cy<=h and 0<span<=w,prefix+"invalid focus")
        check(isinstance(s.get('words'),list) and 1<=len(s["words"])<=3,prefix+"use one to three related items")
        for word in s["words"]:
            check(isinstance(word,list) and len(word)==4 and all(map(nonempty,word)),prefix+"expected [term,gloss,example,translation]")
        if 'extra' in s:
            check(isinstance(s['extra'],list) and all(isinstance(a,list) and len(a)==2 and all(map(nonempty,a)) for a in s['extra']),prefix+"invalid extra")
        if 'tag' in s:
            check(nonempty(s['tag']),prefix+'tag should be a short string')
    if "targets" in d:
        terms=[row[0].strip().casefold() for s in d["stops"] for row in s["words"]]
        missing=[v for v in d["targets"] if v.strip().casefold() not in terms]
        check(not missing,"Missing target(s): "+", ".join(missing))

# Only author-created, inline, decorative SVG. No script, event handlers, links or remote references.
def overlay(path):
    src=path.read_text(encoding="utf8")
    check("<!" not in src and "<?" not in src,"Use a bare SVG fragment")
    root=ET.fromstring(src)
    check(root.tag=="g","Layer must have a single <g> root without namespaces")
    for e in root.iter():
        check(e.tag in "g path rect circle ellipse line polygon polyline text tspan animate animateTransform animateMotion defs linearGradient radialGradient stop clipPath mask".split(),"Unsupported SVG tag "+e.tag)
        for k,v in e.attrib.items():
            check(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]*",k) and not k.lower().startswith(("on","href","style","src")), "Unsupported attribute "+k)
            check(not re.search(r"(?:javascript|data|https?|file):|\\|@import",v,re.I) and ("url" not in v.lower() or re.fullmatch(r"url\(#[a-zA-Z0-9_-]+\)",v)), "Only internal paint references allowed")
            if k=="attributeName":
                check(v in "transform stroke-dashoffset opacity fill-opacity stroke-opacity fill stroke x y x1 x2 y1 y2 cx cy rx ry r width height d points".split(),"Unsafe animate target")
    return ET.tostring(root,encoding='unicode')

def build(source,dest):
    d=json.loads(source.read_text(encoding='utf8'))
    validate(d)
    img=source.parent/d.pop("art")
    mime={'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml'}.get(img.suffix.lower())
    check(mime,"Use a PNG, JPEG, WebP or self-contained SVG")
    check(img.is_file() and img.stat().st_size>0,"Artwork unavailable")
    uri='data:'+mime+';base64,'+base64.b64encode(img.read_bytes()).decode('ascii')
    layer=overlay(source.parent/d.pop('layer')) if d.get('layer') else ''
    strings={"DATA":json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026'),"ART":uri,"LAYER":layer,"TITLE":html.escape(d['title']),"W":str(d['size'][0]),"H":str(d['size'][1])}
    template=(HERE/'story.html').read_text(encoding='utf8')
    page=re.sub(r'@@([A-Z]+)@@',lambda m:strings[m[1]],template)
    check(dest.suffix.lower()=='.html','Output filename must end with .html')
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(page,encoding='utf8')
    print(f"{dest}  {len(d['stops'])} stops, {sum(len(s['words']) for s in d['stops'])} terms, {dest.stat().st_size} bytes")
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("dest",type=Path)
    args=parser.parse_args()
    try:
        build(args.source,args.dest)
    except (KeyError,TypeError,ValueError,ET.ParseError,OSError) as e:
        parser.error(str(e))
