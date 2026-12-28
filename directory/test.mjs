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
async function api(path,data){
  const body=JSON.stringify(data);
  const req=new Request('https://example.org/v1/'+path,{method:'POST',body,headers:{'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body))}});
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
clock+=30*86400000;
assert.equal((await lookup()).error,'missing');
await service.scheduled({},env);
assert.equal(db.prepare('select count(*) as n from directory').get().n,0);
await api('request',publish);
clock+=601000;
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
console.log('PASS directory: rate limit, code binding, replay, lookup, 30 days, cleanup, OTP expiry, attempts, revoke');
