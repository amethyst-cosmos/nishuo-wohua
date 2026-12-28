#!/usr/bin/env python3
"""Insert a reviewed local lesson into the offline player. Never runs the lesson."""
from pathlib import Path
import argparse
import re

HERE=Path(__file__).resolve().parent

def build(module, target):
    if target.suffix != '.html': raise ValueError('Use a .html output')
    output=render_lesson(module)
    target.write_text(output,encoding='utf-8')
    print(target, len(output.encode('utf-8')), 'bytes')

def render_lesson(module, extras=None):
    if module.suffix != '.js':
        raise ValueError('Use a reviewed .js lesson and a new .html output')
    shell=(HERE/'steps.html').read_text(encoding='utf-8')
    shell=shell.replace('/*__TABLE_CSS__*/',(HERE/'table.css').read_text('utf-8'))
    shell=shell.replace('/*__TABLE_JS__*/',(HERE/'table.js').read_text('utf-8'))
    marker='/*__LESSON__*/'
    js=module.read_text(encoding='utf-8')
    if shell.count(marker)!=1 or not re.search(r'\bconst\s+lesson\s*=',js):
        raise ValueError('Missing lesson declaration or template marker')
    if re.search(r'</script\b',js,re.I) or marker in js:
        raise ValueError('Unexpected script boundary in the lesson')
    if extras:
        for token in extras:
            if shell.count(token)!=1:raise ValueError('Invalid template marker '+token)
        extras={**extras,marker:js}
        return re.sub('|'.join(re.escape(k) for k in extras),lambda m:extras[m[0]],shell)
    return shell.replace(marker,js)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module',type=Path)
    parser.add_argument('target',type=Path)
    args=parser.parse_args()
    build(args.module,args.target)
