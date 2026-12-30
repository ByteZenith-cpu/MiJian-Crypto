import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import worker from './worker.mjs';
const sql=new DatabaseSync(':memory:');
sql.exec(readFileSync(new URL('./schema.sql',import.meta.url),'utf8'));
sql.exec("CREATE TABLE directory(id TEXT PRIMARY KEY,pub TEXT,expiry INTEGER); CREATE TABLE challenges(id TEXT PRIMARY KEY); CREATE TABLE quotas(id TEXT PRIMARY KEY); INSERT INTO quotas VALUES('daily'); INSERT INTO challenges VALUES('existing');");
const DB={
 prepare(q){return {bind(...a){const stmt=sql.prepare(q);return {run:()=>({results:stmt.all(...a)}),first:()=>stmt.get(...a)}}}},
 batch(list){return list.map(s=>s.run())}
};
let code,obj;
globalThis.fetch=async(url,options)=>{
 code=JSON.parse(options.body).textContent.match(/Code: (\d+)/)[1];return {ok:true}
};
const VAULT={get:()=>obj,head:()=>obj,delete:()=>{obj=null},put(key,b,{onlyIf:c,customMetadata}){
 if(c.etagMatches?c.etagMatches!==obj?.etag:obj)return null;
 return obj={etag:crypto.randomUUID(),size:b.length,text:()=>b,customMetadata}
}};
let token='';
async function call(route,props={},status=200){
 const body=JSON.stringify({email:'dev@example.com',...props});
 const req=new Request('https://local/'+route,{method:'POST',body,headers:{'content-type':'application/json','content-length':Buffer.byteLength(body),authorization:'Bearer '+token}});
 const res=await worker.fetch(req,{DB,VAULT,SYNC_WRAP_KEY:'ab'.repeat(32),DIRECTORY_SECRET:'z'.repeat(50),BREVO_API_KEY:'test',FROM_EMAIL:'demo@example.com'});
 assert.equal(res.status,status,route+' returned '+res.status);
 return res.json()
}
await call('get',{},401);
await call('request',{email:'bad'},400);
let clock=1700000000000;
Date.now=()=>clock;
await call('request');
await call('request',{},429);
clock+=59000;
await call('request',{},429);
clock+=1000;
await call('request');
console.log('PASS resend blocked at 0 and 59 seconds; allowed at 60');
await call('login',{code:code==='11111111'?'00000000':'11111111'},403);
token=(await call('login',{code})).token;
await call('login',{code},403);
const empty=await call('get');assert.equal(empty.size,0);assert.equal(empty.limit,10485760);
await call('get',{},429);
await call('put',{blob:'legacy',etag:''},426);
const blob='MJS1.'+'A'.repeat(10485760-5);
await call('put',{schema:2,blob:blob+'A',etag:''},413);
sql.exec('DELETE FROM sync_quotas');
await call('put',{schema:2,blob,etag:''});
sql.exec('DELETE FROM sync_quotas');
await call('put',{schema:2,blob,etag:'wrong'},409);
assert.equal((await call('get')).blob,blob);
const backupKey='cd'.repeat(32);
const legacyTag=obj.etag;
const managed={schema:3,blob,backupKey,etag:legacyTag};
sql.exec('DELETE FROM sync_quotas');
assert.equal((await call('get',{schema:3})).legacy,true);
await call('put',managed);
assert(!JSON.stringify(obj.customMetadata).includes(backupKey));
sql.exec('DELETE FROM sync_quotas');
await call('put',{schema:2,blob,etag:obj.etag},426);
sql.exec('DELETE FROM sync_quotas');
await call('put',managed,409);
sql.exec('DELETE FROM sync_quotas');
await call('put',{...managed,etag:obj.etag,backupKey:'dd'.repeat(32)},409);
sql.exec('DELETE FROM sync_quotas');
await call('request');
token=(await call('login',{code})).token;
const restored=await call('get',{schema:3});
assert.equal(restored.backupKey,backupKey);
assert.equal(restored.blob,blob);
sql.exec('DELETE FROM sync_quotas');
const original=obj.customMetadata.wrappedKey;
obj.customMetadata.wrappedKey='0'.repeat(184);
await call('get',{schema:3},503);
obj.customMetadata.wrappedKey=original;
console.log('PASS managed key, migration, stale write, downgrade rejection, second login, tamper');
await call('others');
await call('delete');
await call('get',{},401);
assert(!obj);
await worker.scheduled({}, {DB});
assert.equal(sql.prepare('SELECT id FROM quotas').get().id,'daily');
assert.equal(sql.prepare('SELECT id FROM challenges').get().id,'existing');
console.log('PASS session, quota, OTP, conflict, R2 mock, delete');
