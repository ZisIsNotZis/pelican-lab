delete process.env.DISPLAY;
delete process.env.WAYLAND_DISPLAY;
const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const shell=fs.realpathSync(process.env.CHROMIUM_PATH);
assert.equal(path.basename(shell),'chrome-headless-shell');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:shell,args:['--headless','--disable-background-networking'],env:{...process.env}});
 try {
 for (const width of [390,1280]) {
  const page=await browser.newPage({viewport:{width,height:900}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(require('node:url').pathToFileURL(path.resolve(process.argv[2])).href);
  assert.equal(await page.locator('.pair').count(),215);
  assert.equal(await page.locator('#groupcards article').count(),23);
  assert.equal(await page.locator('#chart circle').count(),10);
  assert.equal(await page.locator('#history tbody tr').count(),18);
  await page.selectOption('#roundFilter','14');
  assert.equal(await page.locator('.pair').count(),39);
  await page.selectOption('#roundFilter','13');
  assert.equal(await page.locator('.pair').count(),30);
  await page.selectOption('#roundFilter','12');
  assert.equal(await page.locator('.pair').count(),52);
  await page.selectOption('#roundFilter','11');
  await page.selectOption('#promptFilter','Be careful.');
  assert.equal(await page.locator('.pair').count(),26);
  await page.locator('details summary').first().click();
  assert.ok(await page.locator('.rating').first().isVisible());
  const result=await page.evaluate(async()=>{
    const imgs=Array.from(document.images);
    await Promise.all(imgs.map(i=>{i.loading='eager';return i.decode()}));
    return [document.documentElement.scrollWidth,imgs.length]
  });
  console.log(width,result,errors);
  assert.equal(result[0],width);
  assert.deepEqual(errors,[]);
  await page.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
