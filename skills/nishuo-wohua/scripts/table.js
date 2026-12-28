// Plain data only. Both players share this table renderer.
function drawStudyTable(host, spec, pick) {
  if (!spec) {
    host.hidden = true;
    host.replaceChildren();
    host._content = null;
    return;
  }
  const {caption,columns,rows,selected} = spec;
  const interactive = typeof pick==='function';
  const isCell = c => c===null || typeof c==='string' || Number.isFinite(c);
  if(typeof caption!=='string' || !caption.trim() || !Array.isArray(columns) || columns.length<2 ||
     !columns.every(c=>typeof c==='string'&&c.trim()) || !Array.isArray(rows) || !rows.length ||
     !rows.every(r=>Array.isArray(r)&&r.length===columns.length&&r.every(isCell)) ||
     selected!=null && (!Number.isInteger(selected)||selected<0||selected>=rows.length))
    throw Error('Expected caption, columns, rectangular data rows, and a valid selected row.');
  host.hidden=false;
  host._pick = pick;
  const signature=JSON.stringify([caption,columns,rows,interactive]);
  if(host._content!==signature){
    const focus=host.contains(document.activeElement)?document.activeElement.closest('tr')?.rowIndex:null;
    const put=(parent,tag,value)=>{
      const elem=document.createElement(tag);
      if(value!==undefined)elem.textContent=value===null?'—':value;
      parent.appendChild(elem);
      return elem;
    };
    const table=document.createElement('table');
    put(table,'caption',caption);
    const head=put(put(table,'thead'),'tr');
    columns.forEach(c=>put(head,'th',c).scope='col');
    const body=put(table,'tbody');
    rows.forEach((values,i)=>{
      const row=put(body,'tr');
      const label=put(row,'th');label.scope='row';
      if(interactive){
        const b=put(label,'button',values[0]);
        b.type='button';b.setAttribute('aria-label',columns[0]+' '+values[0]);
        row.className='selectable';row.onclick=()=>host._pick(i);
      } else label.textContent=values[0]??'—';
      values.slice(1).forEach(v=>put(row,'td',v));
    });
    host.replaceChildren(table);
    host._content=signature;
    if(focus!=null)table.rows[focus]?.querySelector('button')?.focus({preventScroll:true});
  }
  for(const [i,row] of [...host.querySelectorAll('tbody tr')].entries()){
    row.classList.toggle('current',i===selected);
    row.querySelector('button')?.setAttribute('aria-pressed',i===selected);
  }
}
