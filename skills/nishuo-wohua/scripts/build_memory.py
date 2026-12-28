#!/usr/bin/env python3
"""Create an offline visual lesson from local artwork and reviewed claims."""
from html import escape
import argparse, base64, hashlib, json, math, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
from build_card import local, size, check, nonempty

HERE = Path(__file__).resolve().parent
STATUS = ("成立", "有条件", "有误", "待核")

def clean(t):
    check(isinstance(t, str) and t.strip() and not re.search(r'\b(undefined|NaN|\[object Object\])\b',t), "missing or invalid text")
    return t.strip()

def key(t):
    return re.sub(r'\s+', '', t).casefold()

def prepare(data):
    nonempty(data, ["title","alt","intro","origin","art","prompt"])
    check(data["origin"]=="image_gen", "Record actual generated artwork")
    out={k:clean(data[k]) for k in ("title","alt","intro")}
    items=data.get("items")
    check(isinstance(items,list) and items, "items must be a non-empty list")
    out["items"]=[]
    out["accent"]=data.get("accent","#12594f")
    check(isinstance(out["accent"],str) and re.fullmatch(r"#[0-9a-fA-F]{6}",out["accent"]), "accent must be #rrggbb")
    seen=set()
    for i,u in enumerate(items):
        try:
            nonempty(u,["label","source","status","cue","why","fix","example"])
            t={k:clean(u[k]) for k in ("label","source","status","cue","why","fix","example")}
            check(t["status"] in STATUS,"status must be "+"/".join(STATUS))
            if t['status']!='成立':
                check(key(t["source"])!=key(t["fix"]),"explain the revision or missing evidence")
            check(len({key(t[k]) for k in ("why","fix","example")})==3,"separate reason, correction and example")
            for k in ("label","cue"):
                check((k,key(t[k])) not in seen, "duplicate "+k)
                seen.add((k,key(t[k])))
            pos=u.get("at")
            check(isinstance(pos,list) and len(pos)==2 and all(type(a) in (int,float) and math.isfinite(a) and 0<a<100 for a in pos), "at must be [x%,y%] inside artwork")
            check(tuple(pos) not in seen,"two points coincide, choose distinct visual evidence")
            seen.add(tuple(pos))
            t["at"]=pos
            if 'box' in u:
                b=u['box']
                check(isinstance(b,list) and len(b)==4 and all(type(a) in (int,float) and math.isfinite(a) for a in b),'box must be [left,top,width,height] percentages')
                x,y,w,h=b
                check(w>0 and h>0 and 0<=x<=pos[0]<=x+w<=100 and 0<=y<=pos[1]<=y+h<=100,'box must contain at and be inside art')
                t['box']=b
            if t['status']!='成立' and (key(t['source']).startswith(key(t['label'])) and ('=' in t['label'] or '＝' in t['label']) or key(t['source'])==key(t['label'])):
                t['label']='这个说法成立吗？'
            if "evidence" in u:t["evidence"]=clean(u["evidence"])
            if any(k in u for k in ("ask","choices","answer")):
                check(t["status"]!="待核","unverified claims cannot be scored")
                t["ask"]=clean(u.get("ask"))
                c=u.get("choices")
                check(isinstance(c,list) and 2<=len(c)<=8,"need 2 to 8 choices")
                t["choices"]=[clean(v) for v in c]
                check(len({key(x) for x in t["choices"]})==len(c),"duplicate choices")
                check(not any(re.match(r'^(?:[✔✗✓✘❌✅]|正确答案|错误选项|标准答案|准确改写|机械逐词替换)',x) for x in t["choices"]),"remove answer labels")
                a=u.get("answer")
                check(type(a) is int and 0<=a<len(c),"answer must be a zero-based integer")
                t["answer"]=a
                if "reason" in u:t["reason"]=clean(u["reason"])
            out["items"].append(t)
        except ValueError as exc:
            raise ValueError(f"item {i+1}: {exc}") from exc
    return out

def reading(items):
    parts=['<p class="notice">当前为图文阅读版。用浏览器打开本地 HTML，即可点图、遮词和答题。</p>']
    for n,t in enumerate(items,1):
        status=t['status']
        note={'成立':'依据','有误':'错在哪里','有条件':'适用边界','待核':'还缺什么'}[status]
        title=f"{n:02d}　{escape(t['label'])} · {status}"
        parts.append('<details class="static"'+(' open' if n==1 else '')+'><summary>'+title+'</summary>')
        for k,h in [('cue','看图'),('source','原说法 · '+status),('why',note),('fix','如何核实' if status=='待核' else '准确表述'),('example','换个情境验证'),('evidence','依据')]:
            if k in t:parts.append('<p><b>'+h+'</b>　'+escape(t[k])+'</p>')
        parts.append('</details>')
    return ''.join(parts)

def build(src,dst):
    root=src.resolve().parent
    data=json.loads(src.read_text("utf-8"))
    out=prepare(data)
    for i,t in enumerate(out['items'],1):
        if re.search(r"只能|一定要|必须|永远|一律|绝对|不得|不能|不允许|不用于|\b(always|must|never|only)\b",t["why"]+" "+t["fix"],re.I) and not t.get('evidence'):
            print(f"复核第 {i} 项：强限定是否有反例？请用推导或可靠出处说明边界。",file=sys.stderr)
        if 'answer' in t and not t.get('reason'):
            print(f"复核第 {i} 项：检查每一选项代回后是否仍只有一解，讲解是否足以推出答案。",file=sys.stderr)
    picture=local(root,data["art"])
    prompt=local(root,data["prompt"])
    check(prompt.read_text("utf-8").strip(),"keep the real image prompt")
    check(dst.suffix.lower()=='.html' and dst.resolve() not in [picture,prompt,src.resolve(),HERE/'memory.html'],"choose a separate .html output")
    raw=picture.read_bytes()
    mime,w,h=size(raw)
    check(min(w,h)>0,"image dimensions invalid")
    template=(HERE/'memory.html').read_text("utf-8")
    payload=json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    embeds={'@@ART@@':'data:image/'+mime+';base64,'+base64.b64encode(raw).decode('ascii'),'/*DATA*/':payload}
    embeds.update({'@@STATIC@@':reading(out['items']),'@@TITLE@@':escape(out['title']),'@@ALT@@':escape(out['alt']),'@@INTRO@@':escape(out['intro'])})
    html=re.sub(r'@@(?:ART|TITLE|ALT|INTRO|STATIC)@@|/\*DATA\*/',lambda m:embeds[m.group()],template)
    dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_text(html,'utf-8')
    print(dst.name, f"{w}x{h}", hashlib.sha256(raw).hexdigest()[:12],len(out['items']),"points",sum('answer' in x for x in out['items']),"questions")
    print('Structure only. Verify image cues, reasoning and interactions separately.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    try:build(args.source,args.output)
    except (ValueError,OSError,TypeError) as error: parser.error(str(error))
