const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/chromium',args:['--no-sandbox']})
 try {
 const page=await browser.newPage({viewport:{width:375,height:820}})
 page.setDefaultTimeout(4000)
 const report=require('./fixtures/valid.json')
 await page.route('**/dates.json',r=>r.fulfill({json:[report.day]}))
 await page.route('**/'+report.day+'.json',r=>r.fulfill({json:{...report,source:'GFS',issue_utc:'2020-01-01T00:00Z'}}))
 page.on('pageerror',console.log);page.on('console',m=>console.log(m.text()))
 await page.goto('http://127.0.0.1:8509')
 await page.getByText(/Stale forecast/).waitFor()
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await page.locator('summary').first().focus()
 await page.keyboard.press('Enter')
 assert.equal(await page.locator('details[open]').count(),1)
 } finally {await browser.close()}
})()
