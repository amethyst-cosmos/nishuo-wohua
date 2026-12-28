#!/usr/bin/env python3
"""Compile an offline visual collection from plain data and optional local artwork."""
import argparse
import base64
import json
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent

def require(ok, message):
    if not ok:
        raise ValueError(message)

def text(x):
    return isinstance(x, str) and bool(x.strip())

def fields(obj, required, allowed, label):
    require(isinstance(obj, dict), label+' needs an object')
    unknown = obj.keys() - set(required + allowed)
    require(not unknown, label+' unexpected fields '+str(sorted(unknown)))
    for key in required:
        require(text(obj.get(key)), label+' missing text '+key)

def image(path, folder):
    require(text(path) and not Path(path).is_absolute(), 'Use relative image paths')
    f = (folder / path).resolve()
    require(folder in f.parents, 'Keep artwork inside the project')
    mime = {'.png':'png','.jpg':'jpeg','.jpeg':'jpeg','.webp':'webp','.svg':'svg+xml'}.get(f.suffix.lower())
    require(mime, 'Expected PNG, JPEG, WebP or original static SVG')
    return 'data:image/'+mime+';base64,'+base64.b64encode(f.read_bytes()).decode('ascii')

def compile_data(data, folder):
    story = 'story' in data
    art = 'art' in data
    fields(data,['title','intro']+(['alt'] if art else []),['art','story','items'],'collection')
    if story:
        fields(data['story'],['title','start','ending'],[],'story')
    if art:
        data['art'] = image(data['art'],folder)
    require(isinstance(data.get('items'), list) and data['items'], 'items must be a nonempty array')
    seen=set()
    for i,d in enumerate(data['items'],1):
        label = 'item '+str(i)
        keys=['subject','title','body','question','why']
        if story:
            keys += ['place','scene','effect']
        if story and isinstance(d,dict) and 'decision' in d:
            keys += ['decision']
        if isinstance(d,dict) and 'figure' in d:
            keys += ['caption']
        fields(d,keys,['options','answer','sources','note','terms','figure','table']+(['at'] if art else []),label)
        if 'table' in d:
            t=d['table']
            fields(t,['caption'],['columns','rows'],label+' table')
            cols=t.get('columns')
            rows=t.get('rows')
            require(isinstance(cols,list) and len(cols)>=2 and all(map(text,cols)),label+' table headers missing')
            require(isinstance(rows,list) and rows and all(
                    isinstance(r,list) and len(r)==len(cols) and
                    all(v is None or type(v) in (int,float,str) for v in r) for r in rows),
                    label+' expected rows of text, numbers or null matching columns')
        opts=d.get('options')
        require(isinstance(opts,list) and 2<=len(opts)<=6 and all(map(text,opts)) and
                len({s.strip() for s in opts})==len(opts),label+' needs 2–6 distinct options')
        require(type(d.get('answer')) is int and 0<=d['answer']<len(opts),label+' invalid zero-based answer')
        if art:
            xy=d.get('at')
            require(isinstance(xy,list) and len(xy)==2 and
                    all(type(n) in (int,float) and 0<n<100 for n in xy) and tuple(xy) not in seen,
                    label+' needs a unique [x%,y%] position')
            seen.add(tuple(xy))
        if 'figure' in d:
            d['figure']=image(d['figure'],folder)
        if 'note' in d:
            require(text(d['note']),label+' bad note')
        require(isinstance(d.get('terms',[]),list) and all(map(text,d.get('terms',[]))),label+' bad terms')
        require(isinstance(d.get('sources',[]),list),label+' bad sources')
        for s in d.get('sources',[]):
            fields(s,['label'],['url'],label+' source')
            if 'url' in s:
                u=s['url']
                require(text(u) and u.startswith('https://') and urlsplit(u).hostname
                        and not urlsplit(u).username and not any(c.isspace() or c=='\\' for c in u),
                        label+' requires a public HTTPS source')
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--trusted-lab',type=Path,help='Optional self-authored reviewed offline HTML with /*INDEX*/0 marker')
    args=p.parse_args()
    require(args.output.suffix.lower()=='.html','Provide an HTML destination')
    data=compile_data(json.loads(args.input.read_text('utf-8')),args.input.resolve().parent)
    if args.trusted_lab:
        lab=args.trusted_lab.read_text('utf-8')
        require(lab.count('/*INDEX*/0')==1,'Lab needs one /*INDEX*/0 marker')
        data['lab']=lab
    value=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    for a,b in [('<',r'\u003c'),('>',r'\u003e'),('&',r'\u0026')]:
        value=value.replace(a,b)
    template=(HERE/'collection.html').read_text('utf-8')
    template=template.replace('/*__TABLE_CSS__*/',(HERE/'table.css').read_text('utf-8'))
    template=template.replace('/*__TABLE_JS__*/',(HERE/'table.js').read_text('utf-8'))
    require(template.count('/*DATA*/')==1,'Missing collection template marker')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(template.replace('/*DATA*/',value),'utf-8')

if __name__=='__main__':
    main()
