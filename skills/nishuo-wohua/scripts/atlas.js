// Keep the original art and the live model in separate, synchronized layers.
if(atlas.stops.length!==scenes.length)throw Error('The number of map stops must match lesson.scenes.');
document.body.className='atlas';
const card=document.querySelector('article');
const node=(parent,kind,name,content)=>{
  const el=document.createElement(kind);el.className=name;el.textContent=content;parent.appendChild(el);return el;
};
const sub=document.querySelector('aside'),fig=document.querySelector('figure');
sub.insertBefore(fig,$('controls'));
sub.appendChild(document.querySelector('footer'));
const head=document.querySelector('.brandbar');
const actions=node(head,'div','tools','');
actions.appendChild($('notes'));
const drill=node(actions,'button','drill','看图自测');
const toMap=node(sub,'button','plain toMap','↑ 全图');
sub.insertBefore(toMap,$('tag'));
const board=$('artboard');
$('original').alt=atlas.alt;
$('map-title').textContent=atlas.title;
$('map-intro').textContent=atlas.intro;
document.title=atlas.title+' ｜ 你说我画';
const seenStops=new Set(),correct=new Set();
const dots=[],routes=[];
let activeQuiz=0;
const goHome=()=>{$('painting').scrollIntoView({block:'start'});dots[index].focus({preventScroll:true})};
toMap.onclick=goHome;
atlas.stops.forEach((s,i)=>{
  const b=node($('spots'),'button','pin','');
  b.dataset.step=i;b.style.left=s.at[0]+'%';b.style.top=s.at[1]+'%';
  b.setAttribute('aria-label',num(i)+' '+s.label+'，'+scenes[i].question);
  node(b,'span','badge',num(i));node(b,'span','spotname',s.label);
  dots.push(b);
  const r=node($('trail'),'button','part','');
  r.dataset.step=i;node(r,'b','',num(i));node(r,'span','',scenes[i].short||s.label);routes.push(r);
});
function mapProgress(){
  for(const [i,b] of dots.entries()){
    for(const el of [b,routes[i]]){
      el.classList.toggle('seen',seenStops.has(i));
      el.classList.toggle('passed',correct.has(i));
      if(i===index)el.setAttribute('aria-current','step');else el.removeAttribute('aria-current');
      el.title=atlas.stops[i].label+' · '+scenes[i].question+(correct.has(i)?'（已答对）':'');
    }
    b.firstChild.textContent=correct.has(i)?'✓':num(i);
  }
  drill.textContent='看图自测'+(correct.size?' '+correct.size+'/'+scenes.length:'');
}
onMapChange=(i,move)=>{
  if($('gallery').open){$('artslot').appendChild(board);$('gallery').close()}
  seenStops.add(i);mapProgress();
  $('tag').textContent=num(i)+'　'+atlas.stops[i].label+'　/　'+scenes[i].tag;
  $('here').textContent=atlas.stops[i].label;
  $('hint').textContent=atlas.stops[i].cue;
  $('reset').textContent='↺ 重置';
  if(i===scenes.length-1)$('next').textContent='全图自测 →';
  if(move&&matchMedia('(max-width:960px)').matches)card.scrollIntoView({block:'start'});
};
$('next').onclick=()=>index===scenes.length-1?beginQuiz():go(index+1);
$('expand').onclick=()=>{
 pause(false);$('stage').appendChild(board);$('gallery').showModal();
};
$('gallery').onclose=()=>{
 $('artslot').appendChild(board);
 $('stage').classList.remove('zoomed');$('zoom').textContent='放大';$('spots').hidden=false;$('pinsBtn').textContent='隐藏标记';
 if(matchMedia('(max-width:960px)').matches&&document.activeElement!==$('expand'))card.scrollIntoView({block:'start'});
};
$('back').onclick=()=>$('gallery').close();
$('pinsBtn').onclick=()=>{$('spots').hidden=!$('spots').hidden;$('pinsBtn').textContent=$('spots').hidden?'显示标记':'隐藏标记'};
$('zoom').onclick=()=>{
 const big=$('stage').classList.toggle('zoomed');$('zoom').textContent=big?'还原':'放大';
 if(big)dots[index].scrollIntoView({block:'center',inline:'center'});
};
function beginQuiz(){
 pause(false);activeQuiz=index;
 $('test').showModal();questionAt(activeQuiz);
}
function questionAt(i){
 activeQuiz=i;
 const q=atlas.stops[i];
 $('qProgress').textContent=num(i)+'  /  '+scenes.length+'　·　'+q.label;
 $('qHead').textContent=q.question;
 $('qChoices').replaceChildren();$('verdict').textContent='';
 $('qNext').disabled=true;$('qNext').textContent='下一题 →';
 $('revisit').textContent='回看这一站';
 q.options.forEach((opt,k)=>{
  const b=node($('qChoices'),'button','answer',String.fromCharCode(65+k)+'　'+opt);
  b.onclick=()=>{
   if(!$('qNext').disabled)return;
   const ok=k===q.answer;
   b.classList.add(ok?'success':'retry');
   $('verdict').textContent=(ok?'答对了。':'再试一次。')+q.why;
   if(ok){
    correct.add(i);mapProgress();
    $('qNext').disabled=false;
    if(correct.size===scenes.length){
     $('qNext').textContent='完成 ✓';
     $('verdict').textContent+='　整幅图的题目都已答对。';
    }
   }
  };
 });
}
drill.onclick=()=>{if(correct.size===scenes.length)correct.clear();mapProgress();beginQuiz()};
$('qNext').onclick=()=>{
 if(correct.size===scenes.length){$('test').close();goHome();return}
 let n=(activeQuiz+1)%scenes.length;while(correct.has(n))n=(n+1)%scenes.length;
 questionAt(n);
};
$('revisit').onclick=()=>{$('test').close();go(activeQuiz)};
$('returnBtn').onclick=()=>$('test').close();
