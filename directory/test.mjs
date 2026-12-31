import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import service from './worker.mjs';
const db=new DatabaseSync(':memory:');
db.exec(readFileSync(new URL('./schema.sql',import.meta.url),'utf8'));
const DB={
  prepare(sql){
    const q=db.prepare(sql);
    return {bind(...args){return {first:()=>q.get(...args),run:()=>({results:q.all(...args)})}},first:()=>q.get()}
  },
  batch(statements){
    db.exec('BEGIN');
    try {const result=statements.map(s=>s.run());db.exec('COMMIT');return result}
    catch(e){db.exec('ROLLBACK');throw e}
  }
};
let clock=Date.now(),code;
Date.now=()=>clock;
const env={DB,DIRECTORY_SECRET:'a'.repeat(64),FROM_EMAIL:'sender@example.org',BREVO_API_KEY:'fake'};
globalThis.fetch=async (url,options)=>{
  assert.equal(url,'https://api.brevo.com/v3/smtp/email');
  code=JSON.parse(options.body).textContent.match(/Code: (\d{8})/)[1];
  return new Response('{}',{status:201});
};
async function api(path,data,version=2){
  const body=JSON.stringify(data);
  const req=new Request('https://example.org/v'+version+'/'+path,{method:'POST',body,headers:{'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body))}});
  return (await service.fetch(req,env)).json();
}
const email='Lin@example.org',pub=Buffer.from(crypto.getRandomValues(new Uint8Array(32))).toString('base64');
const publish={email,action:'publish',pub},revoke={email,action:'revoke',pub:''};
for(const bad of ['a..b@test.com','.abc@a.co','user.@domain.org','test@-bad.com','t@foo_.com','a'.repeat(65)+'@x.io'])
  assert.equal((await api('request',{...publish,email:bad})).error,'email');
const lookup=()=>api('lookup',{email:email.toLowerCase()});
assert.equal((await lookup()).error,'missing');
assert.equal((await api('request',publish)).sent,true);
assert.equal((await api('request',publish)).error,'limit');
assert.equal((await api('confirm',{...revoke,code})).error,'code');
assert.equal((await api('confirm',{...publish,code})).action,'publish');
assert.equal((await api('confirm',{...publish,code})).error,'code');
assert.equal((await lookup()).pub,pub);
const expiry=Math.floor(clock/1000)+15552000;
assert.equal((await lookup()).expiry,expiry);
assert.equal((await api('lookup',{email},1)).error,'upgrade');
assert.equal((await api('request',publish,1)).error,'upgrade');
assert.equal((await api('confirm',{...publish,code},1)).error,'upgrade');
clock+=179*86400000;
assert.equal((await lookup()).expiry,expiry);
clock+=86400000;
assert.equal((await lookup()).error,'missing');
await service.scheduled({},env);
assert.equal(db.prepare('select count(*) as n from directory').get().n,0);
await api('request',publish);
clock+=600000;
assert.equal((await api('confirm',{...publish,code})).error,'code');
await api('request',publish);
for(let i=0;i<5;i++)await api('confirm',{...publish,code:code==='00000000'?'11111111':'00000000'});
assert.equal((await api('confirm',{...publish,code})).error,'code');
clock+=61000;
await api('request',publish);
await api('confirm',{...publish,code});
assert.equal((await lookup()).pub,pub);
clock+=61000;
await api('request',revoke);
assert.equal((await api('confirm',{...revoke,code})).action,'revoke');
assert.equal((await lookup()).error,'missing');
clock+=61000;
assert.equal((await api('request',publish)).sent,true);
clock+=61000;
assert.equal((await api('request',revoke)).error,'limit');
clock+=86400000;
assert.equal((await api('request',publish)).sent,true);
clock+=86400000;
await api('request',publish);
const other={...publish,pub:Buffer.alloc(32,8).toString('base64')};
assert.equal((await api('confirm',{...other,code})).error,'code');
await api('confirm',{...publish,code});
const historical=Math.floor(clock/1000)+30*86400;
db.prepare('UPDATE directory SET expiry=?').run(historical);
for(const version of [1,2])assert.equal((await api('lookup',{email},version)).expiry,historical);
clock+=86400000;
for(const listing of [publish,other]){
  assert.ok((await api('request',listing)).sent);
  clock+=59000;
  const confirmed=await api('confirm',{...listing,code});
  assert.equal(confirmed.expiry,Math.floor(clock/1000)+15552000);
  assert.equal((await lookup()).pub,listing.pub);
  clock+=86400000;
}
assert.ok((await api('request',revoke,1)).sent);
assert.equal((await api('confirm',{...revoke,code})).error,'code');
assert.equal((await api('confirm',{...revoke,code},1)).expiry,0);
assert.equal((await lookup()).error,'missing');

env.TURNSTILE_SITE_KEY='public';
env.TURNSTILE_SECRET='test';
const mailer=globalThis.fetch;
let action='manage_key';
globalThis.fetch=(url,opts)=>url.includes('siteverify')
  ?Response.json({success:opts.body.get('response')==='valid',hostname:'mijian.fun',action})
  :mailer(url,opts);
async function web(path,data){
  const body=JSON.stringify({...data,token:'valid'});
  const req=new Request('https://example.org/v2/web'+path,{method:'POST',body,headers:{
    Origin:'https://mijian.fun','Content-Type':'application/json','Content-Length':String(body.length)}});
  const res=await service.fetch(req,env);
  assert.equal(res.headers.get('Access-Control-Allow-Origin'),'https://mijian.fun');
  return res.json();
}
clock+=86400000;
assert.equal((await web('',{email})).error,'challenge');
assert.ok((await web('/request',publish)).sent);
assert.equal((await web('/confirm',{...publish,code})).expiry,Math.floor(clock/1000)+15552000);
action='lookup';
assert.equal((await web('',{email})).pub,pub);
console.log('PASS directory: rate limit, code binding, replay, lookup, 180 days, legacy, Turnstile, cleanup, OTP expiry, attempts, revoke');
