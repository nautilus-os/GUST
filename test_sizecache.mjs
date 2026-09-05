import fs from 'fs';
const html = fs.readFileSync('/home/lane/GUST/index.html','utf8');
// extract the two helpers verbatim from the file
function grab(name){ const i=html.indexOf('async function '+name); const j=html.indexOf('function '+name);
  const start = i>=0?i:j; // find matching braces
  let depth=0, k=html.indexOf('{',start), s=k;
  for(;k<html.length;k++){ if(html[k]==='{')depth++; else if(html[k]==='}'){depth--; if(depth===0){k++;break;}} }
  return html.slice(start,k);
}
const shouldSrc = html.match(/function shouldSizeValidate[\s\S]*?\n            \}/)[0];
const probeSrc = grab('probeRemoteSize');
// stubs
let ls = { getItem: ()=>null };
let calls = [];
async function doFetch(url, opts){
  calls.push(opts.method + (opts.headers&&opts.headers.Range?' '+opts.headers.Range:''));
  if(opts.method==='HEAD') return { headers: mockHead };
  return { headers: mockRange };
}
let mockHead={}, mockRange={};
function sizeValidateEnabled(){ return ls.getItem('gust:cache:sizevalidate:v1') !== '0'; }
const _f = new Function('doFetch','sizeValidateEnabled', shouldSrc+'\n'+probeSrc+'\nreturn {shouldSizeValidate, probeRemoteSize};');
const {shouldSizeValidate, probeRemoteSize} = _f(doFetch, sizeValidateEnabled);

let pass=0, fail=0;
function ok(c,n){ if(c){pass++;} else {fail++; console.log('FAIL',n);} }

// shouldSizeValidate
ok(shouldSizeValidate('u',{method:'GET'},{size:100000})===true,'validate large GET');
ok(shouldSizeValidate('u',{method:'GET'},{size:1000})===false,'skip tiny');
ok(shouldSizeValidate('u',{method:'POST'},{size:100000})===false,'skip POST');
ok(shouldSizeValidate('u',{__sizeProbe:1},{size:100000})===false,'skip probe re-entry');
ok(shouldSizeValidate('u',{internal:1},{size:100000})===false,'skip internal');
ok(shouldSizeValidate('u',{},{size:null})===false,'skip unknown size');
ls={getItem:()=>'0'};
ok(shouldSizeValidate('u',{method:'GET'},{size:100000})===false,'pref off disables');
ls={getItem:()=>null};

// probeRemoteSize: HEAD content-length
calls=[]; mockHead={'content-length':'123456'};
ok(await probeRemoteSize('u',{})===123456,'HEAD content-length');
ok(calls.length===1 && calls[0]==='HEAD','HEAD only when it answers');

// HEAD empty -> Range fallback
calls=[]; mockHead={}; mockRange={'content-range':'bytes 0-0/987654'};
ok(await probeRemoteSize('u',{})===987654,'Range fallback');
ok(calls.includes('GET bytes=0-0'),'issued Range probe');

// neither -> null
calls=[]; mockHead={}; mockRange={};
ok(await probeRemoteSize('u',{})===null,'unknown size -> null');

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail?1:0);
