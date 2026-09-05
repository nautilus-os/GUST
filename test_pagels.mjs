import fs from 'fs';
const html = fs.readFileSync('/home/lane/GUST/index.html','utf8');

// ---- Parent side: extract pageLS store fns ----
function grabFn(sig){
  const i=html.indexOf(sig); if(i<0) throw new Error('not found: '+sig);
  let d=0,k=html.indexOf('{',i),s=k;
  for(;k<html.length;k++){if(html[k]==='{')d++;else if(html[k]==='}'){d--;if(d===0){k++;break;}}}
  return html.slice(i,k);
}
const parentSrc = [
  html.match(/let pageLS = \(\(\) => \{[\s\S]*?\}\)\(\);/)[0],
  html.match(/let _plsSaveT = null;/)[0],
  grabFn('function savePageLS()'),
  grabFn('function getPageLS('),
  grabFn('function setPageLSItem('),
  grabFn('function removePageLSItem('),
  grabFn('function clearPageLS('),
].join('\n');

let pass=0,fail=0; const ok=(c,n)=>{c?pass++:(fail++,console.log('FAIL',n));};

// mock top-window localStorage (persists across "reload" via backing object)
function makeParent(backing){
  const localStorage = {
    _d: backing,
    getItem:k=>k in backing?backing[k]:null,
    setItem:(k,v)=>{backing[k]=String(v);},
    removeItem:k=>{delete backing[k];},
  };
  // savePageLS uses setTimeout(...,400); make setTimeout synchronous for the test
  const setTimeout=(fn)=>fn();
  const f=new Function('localStorage','setTimeout', parentSrc + '\nreturn {getPageLS,setPageLSItem,removePageLSItem,clearPageLS,_dump:()=>JSON.parse(localStorage.getItem("gust:pagels:v1")||"{}")};');
  return f(localStorage,setTimeout);
}
const backing={};
let P=makeParent(backing);
P.setPageLSItem('https://a.com','cookie_consent','accepted');
P.setPageLSItem('https://a.com','theme','dark');
P.setPageLSItem('https://b.com','x','1');
ok(P.getPageLS('https://a.com').cookie_consent==='accepted','set/get a.com');
ok(P.getPageLS('https://a.com').theme==='dark','multi-key');
ok(P.getPageLS('https://b.com').x==='1','origin isolation');
ok(Object.keys(P.getPageLS('https://a.com')).indexOf('x')===-1,'no cross-origin leak');
// persisted to localStorage?
ok(backing['gust:pagels:v1'] && JSON.parse(backing['gust:pagels:v1'])['https://a.com'].cookie_consent==='accepted','persisted to LS');
// "restart": rebuild from same backing
let P2=makeParent(backing);
ok(P2.getPageLS('https://a.com').cookie_consent==='accepted','survives restart');
P2.removePageLSItem('https://a.com','theme');
ok(P2.getPageLS('https://a.com').theme===undefined,'remove key');
ok(P2.getPageLS('https://a.com').cookie_consent==='accepted','remove keeps others');
P2.clearPageLS('https://a.com');
ok(Object.keys(P2.getPageLS('https://a.com')).length===0,'clear origin');
ok(P2.getPageLS('https://b.com').x==='1','clear one origin keeps others');

// ---- Child side: extract mkStore, verify seed + write-through ----
const mkStoreSrc = html.match(/const mkStore = \(getNative, persist\) => \{[\s\S]*?\n\};/)[0];
const posted=[];
const INIT_LS={cookie_consent:'accepted', n:'5'};
const parent={postMessage:m=>posted.push(m)};
const ORIGIN='https://a.com';
const pfx='_s_'+ORIGIN+'_';
const childF=new Function('INIT_LS','parent','ORIGIN','pfx', mkStoreSrc + '\nreturn mkStore;');
const mkStore=childF(INIT_LS,parent,ORIGIN,pfx);
// getNative throws (opaque-origin simulation) -> mem+persist path
const store=mkStore(()=>{throw new Error('opaque')}, true);
ok(store.getItem('cookie_consent')==='accepted','child seeded from INIT_LS');
ok(store.getItem('n')==='5','child seeded multi');
ok(store.getItem('missing')===null,'child miss -> null');
store.setItem('newkey','v1');
ok(store.getItem('newkey')==='v1','child setItem local');
ok(posted.some(m=>m.t==='lsSet'&&m.k==='newkey'&&m.v==='v1'&&m.origin===ORIGIN),'child write-through lsSet');
store.removeItem('n');
ok(store.getItem('n')===null,'child removeItem local');
ok(posted.some(m=>m.t==='lsRemove'&&m.k==='n'),'child write-through lsRemove');
store.clear();
ok(store.length===0,'child clear');
ok(posted.some(m=>m.t==='lsClear'&&m.origin===ORIGIN),'child write-through lsClear');
// sessionStorage (persist=false): no seeding, no posts
posted.length=0;
const sess=mkStore(()=>{throw new Error('opaque')}, false);
ok(sess.getItem('cookie_consent')===null,'session NOT seeded');
sess.setItem('s','1');
ok(posted.length===0,'session no write-through');

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail?1:0);
