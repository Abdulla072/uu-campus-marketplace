const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {JSDOM}=require('jsdom');
const scripts=['mock-data','products','auth','requests','messages','validation','main','integration'].map(x=>fs.readFileSync(path.join(__dirname,'../static/js',x+'.js'),'utf8')).join('\n');
const product={id:1,title:'Sample book',description:'Demo',price:300,category:'Books',condition:'Good',department:'CSE',status:'Available',approved:true,owner:false,seller:'Sample catalog',created:'2026-12-07T00:00:00Z'};
async function main(){
 for(const page of ['index','marketplace','product_details','login','register','dashboard','profile','wishlist','my_products','messages','requests','sell_product','report']){
  const dom=new JSDOM(`<body data-page="${page}"><div id="header"></div><main id="app"></main><div id="footer"></div></body>`,{url:'http://localhost/'+page+'.html?id=1',runScripts:'outside-only'});
  const w=dom.window;let saved=false;
  w.fetch=async (url,opts)=>({ok:true,json:async()=>url.includes('session/')?{user:{name:'Demo',department:'CSE'}}:url.includes('profile/')?{name:'Demo',department:'CSE'}:url.includes('wishlist/')?(opts.method==='POST'?{saved:saved=!saved}:{results:saved?[product]:[]}):url.includes('requests/')||url.includes('demo-messages/')?{results:[]}:url.includes('mine=1')?{count:0,results:[]}:{count:1,results:[product]}});
  w.eval(scripts);
  await new Promise(r=>setTimeout(r,30));
  assert.ok(w.document.querySelector('.brand'),page);
  assert.doesNotMatch(w.document.querySelector('#app').textContent,/Unable to load marketplace/);
  if(page==='marketplace'){
    assert.equal(w.document.querySelectorAll('.card').length,1);
    w.document.querySelector('[data-save]').click();await new Promise(r=>setTimeout(r,30));assert.ok(saved);
  }
  dom.window.close();
 }
 console.log('13 integrated DOM page smoke tests passed.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
