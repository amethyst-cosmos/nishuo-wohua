/* Offline regression for a locally authored, reviewed build_memory.py output. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),url=require('node:url'),assert=require('node:assert/strict');
async function test(){
 const file=path.resolve(process.argv[2]),href=url.pathToFileURL(file).href;
 const raw=fs.readFileSync(file,'utf8'),m=raw.match(/const data=(\{.*?\});\nconst \$=/s);
 assert(m,'Expected a memory lesson');
 const {items}=JSON.parse(m[1]),quiz=items.map((x,i)=>'answer' in x?i:-1).filter(i=>i>=0);
 const {chromium}=require('playwright'),browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try{
 if(raw.includes('id="reading"')){
  const page=await browser.newPage({javaScriptEnabled:false,offline:true,viewport:{width:390,height:844}});
  await page.goto(href);
  assert.equal(await page.locator('#reading .static').count(),items.length);
  assert(await page.locator('#reading .notice').isVisible());
  assert(!(await page.locator('nav').isVisible()));
  for(const [i,t] of items.entries()){
   const row=page.locator('#reading .static').nth(i);
   if(i)await row.locator('summary').click();
   const text=await row.innerText();
   for(const key of ['source','why','fix','example'])assert(text.replace(/\s/g,'').includes(t[key].replace(/\s/g,'')),key+' static '+i)
  }
  await page.close();console.log('Static reading OK');
 }
 for(const width of [1440,390,320]){
  const touch=width<600;
  const context=await browser.newContext({viewport:{width,height:touch?844:900},offline:true,hasTouch:touch,isMobile:touch,serviceWorkers:'block',reducedMotion:'reduce'});
  const errors=[];
  await context.route('**/*',r=>{if(r.request().url()===href||r.request().url().startsWith('data:'))return r.continue();errors.push('nonlocal resource');return r.abort()});
  const p=await context.newPage();p.setDefaultTimeout(4000);
  p.on('pageerror',e=>errors.push(e.message));
  const l=q=>p.locator(q),hit=async q=>{let a=l(q);await (touch?a.tap():a.click())},txt=q=>l(q).innerText();
  await p.goto(href);
  await p.evaluate(()=>document.fonts.ready);
  const screen=async()=>{
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'horizontal overflow');
   assert(!/\b(undefined|NaN)\b|\[object Object\]/.test(await txt('body')),'invalid text');
   const bad=await p.evaluate(()=>[...document.querySelectorAll('button')].filter(n=>{
    const b=n.getBoundingClientRect(),x=b.x+b.width/2,y=b.y+b.height/2;
    return !n.closest("details:not([open])")&&b.width&&b.height&&x>0&&x<innerWidth&&y>0&&y<innerHeight&&!n.closest('#index')&&!n.contains(document.elementFromPoint(x,y))
   }).map(n=>n.innerText));
   assert.deepEqual(bad,[],'blocked control: '+bad.join(','))
  };
  const snap=async title=>{if(process.env.CARD_QA_DIR)await p.screenshot({path:path.join(process.env.CARD_QA_DIR,width+'-'+title+'.png'),animations:'disabled'})};
  const select=i=>hit('#index [data-point="'+i+'"]');
  assert(await l('#art').evaluate(img=>img.naturalWidth>0&&img.src.startsWith('data:image/')));
  await screen();await snap('start');
  assert.equal(await l('#index button').count(),items.length);
  await hit('#clean');assert(!(await l('#stage').isVisible()));await hit('#clean');
  for(let i=0;i<items.length;i++){
   await select(i);let t=items[i];
   let body=await txt('#body');for(const k of ['source','cue','why','fix','example'])assert(body.includes(t[k].replace(/\s+/g,' '))||body.includes(t[k]),k+' missing '+i);
   assert(await l('#stage [aria-pressed=true][data-point="'+i+'"]').isVisible());
   await screen()
  }
  await hit('#stage [aria-pressed=true]');
  const count=items.filter(x=>x.status!=='成立').length;
  if(count){await hit('#review');assert.equal(await l('#index button').count(),count);await hit('#read')}
  await hit('#inventory summary');await screen();const old=await txt('#rows');await hit('#mask');
  assert((await l('#rows td:last-child').allInnerTexts()).every(s=>s==='•••'));
  await hit('#mask');await screen();assert.equal(await txt('#rows'),old);
  await hit('#inventory summary');
  if(quiz.length){
   await hit('#test');
   let correct=0,done=0;
   for(const i of quiz){
    const t=items[i],right=t.answer,wrong=(right+1)%t.choices.length;
    await select(i);assert.equal(await l('#feedback').count(),0);
    assert(!(await l('#inventory').isVisible()));
    assert.equal(await l('.choices [aria-pressed=true]').count(),0);
    assert.equal(await l('.choices .yes,.choices .no').count(),0);
    done++;
    for(const a of [wrong,right,wrong,right]){
     await hit('[data-choice="'+a+'"]');
     const good=a===right;
     assert.equal(await txt('#feedback strong'),good?'答对了':'再想一想');
     const feedback=await txt('#feedback');
     assert(feedback.includes('你的选择 · '+t.choices[a])&&feedback.includes('正确答案 · '+t.choices[right]));
     assert(feedback.includes(t.reason||t.why));
     assert.equal(await l('.choices [aria-pressed=true]').getAttribute('data-choice'),String(a));
     assert.deepEqual((await txt('#score')).match(/\d+/g).map(Number),[done,quiz.length,correct+Number(good)]);
     await screen()
    }
    correct++;
   }
   await snap('quiz');await hit('#reset');assert.equal(await l('#feedback').count(),0);
   assert.deepEqual((await txt('#score')).match(/\d+/g).map(Number),[0,quiz.length,0])
  }
  assert.deepEqual(errors,[]);await context.close();
  console.log(width,'px,',items.length,'items,',count,'review entries,',quiz.length,'questions OK');
 }
 }finally{await browser.close()}
}
if(!process.argv[2]){console.error('node check_memory.js lesson.html');process.exitCode=2}
else test().catch(e=>{console.error(e.message);process.exitCode=1});
