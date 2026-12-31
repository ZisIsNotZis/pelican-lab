delete process.env.DISPLAY;
delete process.env.WAYLAND_DISPLAY;
const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const shell=fs.realpathSync(process.env.CHROMIUM_PATH);
assert.equal(path.basename(shell),'chrome-headless-shell');
const dir=fs.mkdtempSync('/tmp/pelican4-adoption-');
(async()=>{
const ctx=await chromium.launchPersistentContext(dir,{headless:true,executablePath:shell,args:['--headless','--disable-background-networking'],env:{...process.env}});
try{
for(const width of [1280,390]){
 const p=await ctx.newPage(),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.setViewportSize({width,height:900});p.setDefaultTimeout(5000);
 await p.goto(require('node:url').pathToFileURL(path.resolve(process.argv[2])).href);
 if(await p.locator('#verdict').count()){
  assert.equal(await p.locator('#format8 .case8').count(),48);
  assert.equal(await p.locator('#format8 .response8').count(),528);
  await p.locator('#format8 > details > summary').first().click();
  await p.locator('#format8 .case8 > summary').first().click();
  assert.ok(await p.locator('#format8 .response8').first().isVisible());
  assert.equal(await p.locator('#budget7 details').count(),40);
  assert.equal(await p.locator('#budget7 td').count(),800);
  await p.locator('#budget7 summary').first().click();
  assert.ok(await p.locator('#budget7 details table').first().isVisible());
  assert.equal(await p.locator('#drafts details').count(),14);
  assert.equal(await p.locator('#drafts td').count(),162);
  await p.locator('#drafts summary').first().click();
  assert.ok(await p.locator('#drafts table').first().isVisible());
  assert.equal(await p.locator('#sample option').count(),18);
  assert.equal(await p.locator('#summary article').count(),4);
  for(const domain of ['records','rules','plans']){
   await p.selectOption('#domain',domain);
   assert.equal(await p.locator('#sample option').count(),6);
   for(const id of await p.locator('#sample option').evaluateAll(nodes=>nodes.map(n=>n.value))){
    await p.selectOption('#sample',id);
    assert.equal(await p.locator('#detail .answer').count(),4);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
   }
  }
  await p.locator('a[href="transfer.html"]').click();
 }
 assert.equal(await p.locator('#sample option').count(),30);
 assert.equal(await p.locator('#examples .answer').count(),4);
 assert.equal(await p.locator('#sample').inputValue(),'overlap');
 const prev=await p.locator('#totals').innerText();
 await p.selectOption('#metric','score');assert.notEqual(prev,await p.locator('#totals').innerText());
 await p.selectOption('#domain','sql');await p.selectOption('#sample','session_gaps');assert.match(await p.locator('#task-text').innerText(),/30 minutes/);
 await p.selectOption('#domain','all');await p.selectOption('#split','none');assert.equal(await p.locator('#sample option').count(),2);
 await p.selectOption('#split','repeat');assert.equal(await p.locator('#sample option').count(),30);assert.equal(await p.locator('#examples .answer').count(),3);
 await p.selectOption('#split','probe');assert.equal(await p.locator('#sample option').count(),10);
 await p.selectOption('#split','pilot');assert.equal(await p.locator('#sample option').count(),10);
 assert.equal(await p.locator('#pictures img').count(),17);
 assert.ok(await p.locator('#pictures img').evaluateAll(els=>els.every(x=>x.naturalWidth>0)));
 console.log('viewport',width,'document',await p.evaluate(()=>document.documentElement.scrollWidth),'errors',errors);
 assert.equal(errors.length,0);
 await p.locator('a[href="third.html"]').first().click();
 await p.selectOption('#limit','8192');assert.match(await p.locator('#total').innerText(),/^80 /);
 await p.close();
}
}finally{await ctx.close();fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
