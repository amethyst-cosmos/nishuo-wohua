#!/usr/bin/env python3
"""Assemble a locally generated painting and an authored lesson. No API or external fetch."""
import html, argparse, base64, hashlib, json, math, re, struct, sys
from pathlib import Path
sys.dont_write_bytecode=True
from build_steps import render_lesson
HERE=Path(__file__).resolve().parent

def check(ok, message):
    if not ok: raise ValueError(message)

def local(home, filename):
    check(isinstance(filename,str) and filename.strip() and not Path(filename).is_absolute(),'Use a relative path')
    f=(home/filename).resolve()
    check(home in f.parents and f.is_file(),'Missing or outside project: '+filename)
    return f

def size(raw):
    if raw.startswith(b'\x89PNG\r\n\x1a\n') and raw[12:16]==b'IHDR' and b'IEND' in raw[-16:]:
        return ('png',*struct.unpack('>II',raw[16:24]))
    if raw.startswith(b'\xff\xd8') and raw.endswith(b'\xff\xd9'):
        i=2
        while i+9<len(raw) and raw[i]==255:
            i+=1
            while i+8<len(raw) and raw[i]==255:i+=1
            if raw[i] in (192,193,194,195,197,198,199,201,202,203,205,206,207):
                h,w=struct.unpack('>HH',raw[i+4:i+8])
                return 'jpeg',w,h
            if raw[i] in (218,217):break
            i+=1+int.from_bytes(raw[i+1:i+3],'big')
    raise ValueError('Use the original Image Generation PNG or JPEG. Check the file for corruption.')

def nonempty(d,keys):
    check(isinstance(d,dict),'Expected a JSON object')
    for k in keys:
        check(isinstance(d.get(k),str) and d[k].strip(),'Missing '+k)

def assemble(source,lesson,target):
    home=source.resolve().parent
    d=json.loads(source.read_text('utf-8'))
    nonempty(d,['art','alt','origin','prompt'])
    check(d['origin']=='image_gen','The final card needs an Image Generation artwork record')
    prompt=local(home,d['prompt']).read_text('utf-8').strip()
    check(prompt,'Keep the actual generation prompt with the artwork')
    raw=local(home,d['art']).read_bytes()
    kind,w,h=size(raw)
    check(min(w,h)>0,'Invalid image size')
    check(target.suffix.lower()=='.html' and target.resolve() not in (lesson.resolve(),source.resolve(),local(home,d['prompt']),local(home,d['art'])),'Choose a separate .html destination')
    def as_json(value):
        return json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    uri='data:image/'+kind+';base64,'+base64.b64encode(raw).decode('ascii')
    if lesson.suffix.lower()=='.html':
        # Free composition. Only trusted, reviewed local markup is an executable input.
        body=lesson.read_text('utf-8')
        check('@@IMAGE@@' in body and re.search(r'<script\b',body,re.I),'Add the generated artwork and local interaction code')
        public={k:d[k] for k in ('title','intro','alt','stops','public') if k in d}
        subs={'@@IMAGE@@':uri,'@@ALT@@':html.escape(d['alt'],quote=True),'/*__DATA__*/':as_json(public)}
        page=re.sub('|'.join(map(re.escape,subs)),lambda m:subs[m[0]],body)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(page,'utf-8')
        print(target.name,w,h,'custom',hashlib.sha256(raw).hexdigest()[:12])
        return
    nonempty(d,['title','intro'])
    check(isinstance(d.get('stops'),list) and d['stops'],'No map stops')
    seen=set()
    for st in d['stops']:
        nonempty(st,['label','cue','question','why'])
        xy=st.get('at')
        check(isinstance(xy,list) and len(xy)==2 and all(type(v) in (float,int) and math.isfinite(v) and 0<v<100 for v in xy),'Use [x%,y%] inside artwork')
        check(tuple(xy) not in seen,'Coincident map pins')
        seen.add(tuple(xy))
        opts=st.get('options')
        check(isinstance(opts,list) and 2<=len(opts) and all(isinstance(x,str) and x.strip() for x in opts) and len(set(map(str.strip,opts)))==len(opts),'Need distinct choices')
        check(type(st.get('answer')) is int and 0<=st['answer']<len(opts),'Bad answer index')
    # Keep the prompt and filenames out of the shareable HTML. Use an explicit allowlist.
    cfg={k:d[k] for k in ('title','intro','alt')}
    cfg['stops']=[{k:s[k] for k in ('label','at','cue','question','options','answer','why')} for s in d['stops']]
    cfg['sha256']=hashlib.sha256(raw).hexdigest()
    payload=as_json(cfg)
    extras={
        '/*__MAP_STYLE__*/':(HERE/'atlas.css').read_text('utf-8'),
        '<!--__PANORAMA__-->':(HERE/'atlas.html').read_text('utf-8').replace('@@IMAGE@@','data:image/'+kind+';base64,'+base64.b64encode(raw).decode('ascii')),
        '/*__MAP_CODE__*/':"const atlas="+payload+";\n"+(HERE/'atlas.js').read_text('utf-8'),
    }
    if 'styleFile' in d:
        css=local(home,d['styleFile']).read_text('utf-8')
        check(not re.search(r'</style|@import|url\s*\(',css,re.I),'Use local CSS without external references')
        extras['/*__MAP_STYLE__*/']+=chr(10)+css
    page=render_lesson(lesson,extras)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(page,'utf-8')
    print(target.name, str(w)+'×'+str(h),len(seen),'stops',cfg['sha256'][:12])
    if min(w,h)<800:print('Check fine detail and label legibility on large screens.',file=sys.stderr)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('map','module','output'):p.add_argument(name,type=Path)
    a=p.parse_args()
    try:assemble(a.map,a.module,a.output)
    except (ValueError,OSError,struct.error) as e:p.error(str(e))
