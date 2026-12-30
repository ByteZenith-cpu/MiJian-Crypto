const headers = {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'};
const reply = (data,status=200) => Response.json(data,{status,headers});
const fail = (error,status=400) => reply({error},status);
const encode = s => new TextEncoder().encode(s);
const hex = b => Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,'0')).join('');
const now = () => Math.floor(Date.now()/1000);
function randomCode(){
  const x=new Uint32Array(1);
  do {crypto.getRandomValues(x)} while(x[0]>=4200000000);
  return String(x[0]%100000000).padStart(8,'0');
}
function validEmail(s) {
  const parts=s.split('@');
  return s.length<=254 && parts.length===2 && /^[a-z0-9_+%.-]{1,64}$/.test(parts[0])
    && !s.includes('..') && !s.startsWith('.') && !parts[0].endsWith('.')
    && parts[1].includes('.') && parts[1].split('.').every(x=>/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(x));
}

const max=10*1024*1024;
const validKey = value => typeof value==='string' && /^[0-9a-f]{64}$/.test(value);

// Store the encrypted backup key alongside its ciphertext in one conditional R2 write.
async function wrappingKey(env){
  if(!validKey(env.SYNC_WRAP_KEY))throw new Error('missing wrap key');
  const bytes=Uint8Array.from(env.SYNC_WRAP_KEY.match(/../g), pair=>parseInt(pair,16));
  return crypto.subtle.importKey('raw',bytes,'AES-GCM',false,['encrypt','decrypt']);
}
async function wrapKey(env,id,value){
  const iv=crypto.getRandomValues(new Uint8Array(12));
  const ciphertext=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:encode('MJS3:'+id)},
    await wrappingKey(env),encode(value));
  return hex(iv)+hex(ciphertext);
}
async function unwrapKey(env,id,wrapped){
  if(!/^[0-9a-f]{184}$/.test(wrapped))throw new Error('invalid metadata');
  const bytes=Uint8Array.from(wrapped.match(/../g),pair=>parseInt(pair,16));
  const plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(0,12),additionalData:encode('MJS3:'+id)},
    await wrappingKey(env),bytes.slice(12));
  const value=new TextDecoder().decode(plain);
  if(!validKey(value))throw new Error('invalid backup key');
  return value;
}
async function handle(req,env){
  const path=new URL(req.url).pathname;
  if(!env.DB||!env.VAULT||!env.BREVO_API_KEY||!env.FROM_EMAIL||!(env.DIRECTORY_SECRET?.length>=32))return fail('config',503);
  if(path==='/health')return reply({service:'mijian-sync',version:1,managedBackup:validKey(env.SYNC_WRAP_KEY)});
  if(req.method!=='POST'||req.headers.get('Content-Type')!=='application/json')return fail('invalid');
  const length=Number(req.headers.get('Content-Length'));
  if(!(length>0&&length<=(path==='/put'?max+1024:1024)))return fail('size',413);
  const data=await req.json();
  if(typeof data?.email!=='string')return fail('email');
  const email=data.email.trim().toLowerCase();
  if(!validEmail(email))return fail('email');
  const db=env.DB,t=now();
  const stmt=(sql,...args)=>db.prepare(sql).bind(...args);
  const secret=await crypto.subtle.importKey('raw',encode(env.DIRECTORY_SECRET),{name:'HMAC',hash:'SHA-256'},false,['sign']);
  const digest=async (...fields)=>hex(await crypto.subtle.sign('HMAC',secret,encode(JSON.stringify(fields))));
  const id=await digest('mail',email);
  const ip=await digest('ip',req.headers.get('CF-Connecting-IP')||'unknown');
  async function quota(key,secs,limit) {
    const result=await stmt('INSERT INTO sync_quotas(id,n,expiry) VALUES(?,1,?) ON CONFLICT(id) DO UPDATE SET n=CASE WHEN expiry<=? THEN 1 ELSE n+1 END,expiry=CASE WHEN expiry<=? THEN ? ELSE expiry END WHERE expiry<=? OR n<? RETURNING n',
      key,t+secs,t,t,t+secs,t,limit).first();
    return !!result;
  }
  if(!await quota('all'+ip,3600,60))return fail('limit',429);

  const proof=code=>digest('login',id,code);
  if(path==='/request'){
    if(!await quota('request'+ip,3600,10)||!await quota('wait'+id,60,1)||
       !await quota('mail'+id,86400,5)||!await quota('daily',86400,200))return fail('limit',429);
    const code=randomCode();
    const auth=await proof(code);
    await stmt('INSERT OR REPLACE INTO sync_challenges(id,proof,tries,expiry) VALUES(?,?,0,?)',id,auth,t+600).run();
    const op='登录密笺账号 / Sign in to MiJian';
    const res=await fetch('https://api.brevo.com/v3/smtp/email',{
      method:'POST',redirect:'error',signal:AbortSignal.timeout(9000),
      headers:{'content-type':'application/json','api-key':env.BREVO_API_KEY},
      body:JSON.stringify({sender:{email:env.FROM_EMAIL,name:'MiJian'},to:[{email}],
        subject:'密笺 · MiJian verification code',
        textContent:op+'\n\n验证码 / Code: '+code+'\n\n10 分钟有效。仅在本人发起的密笺窗口输入。请勿转发，非本人操作请忽略。\nExpires in 10 minutes. Never share this code. Ignore this message if you did not request it.'})
    });
    if(!res.ok){
      await stmt('DELETE FROM sync_challenges WHERE id=? AND proof=?',id,auth).run();
      return fail('mail',502);
    }
    // Begin the full cooldown when Brevo accepts the message.
    await stmt('UPDATE sync_quotas SET expiry=? WHERE id=?',Math.ceil(Date.now()/1000)+60,'wait'+id).run();
    return reply({sent:true});
  }
  if(path==='/login'){
    if(typeof data.code!=='string'||!/^\d{8}$/.test(data.code))return fail('code');
    const auth=await proof(data.code);
    const token=hex(crypto.getRandomValues(new Uint8Array(32)));
    const hash=await digest('session',token);
    const [issued]=await db.batch([
      stmt('INSERT INTO sync_sessions SELECT ?,?,? WHERE EXISTS(SELECT 1 FROM sync_challenges WHERE id=? AND proof=? AND expiry>? AND tries<5) RETURNING token',hash,id,t+30*86400,id,auth,t),
      stmt('DELETE FROM sync_challenges WHERE id=? AND proof=?',id,auth),
      stmt('UPDATE sync_challenges SET tries=tries+1 WHERE id=? AND tries<5',id),
      stmt('DELETE FROM sync_sessions WHERE rowid IN (SELECT rowid FROM sync_sessions WHERE id=? ORDER BY expiry DESC,rowid DESC LIMIT -1 OFFSET 5)',id)
    ]);
    return issued.results.length?reply({token,limit:max}):fail('code',403);
  }
  const token=req.headers.get('Authorization')||'';
  if(!/^Bearer [a-f0-9]{64}$/.test(token))return fail('session',401);
  const hash=await digest('session',token.slice(7));
  if(!await stmt('SELECT 1 FROM sync_sessions WHERE token=? AND id=? AND expiry>?',hash,id,t).first())return fail('session',401);
  if(path==='/logout'||path==='/others'){
    await stmt('DELETE FROM sync_sessions WHERE id=? AND token'+(path==='/others'?'<>':'=')+'?',id,hash).run();
    return reply({ok:true});
  }
  const key='v1/'+id;
  if(path==='/get'){
    if(!await quota('sync'+hash,60,1))return fail('limit',429);
    const obj=await env.VAULT.get(key);
    const managed=data.schema===3;
    if(managed&&!validKey(env.SYNC_WRAP_KEY))return fail('config',503);
    if(!obj)return reply({etag:'',size:0,limit:max,...(managed?{schema:3}: {})});
    const wrapped=obj.customMetadata?.wrappedKey;
    if(wrapped&&!managed)return fail('upgrade',426);
    const result={etag:obj.etag,size:obj.size,limit:max};
    if(managed){
      result.schema=3;
      if(wrapped)result.backupKey=await unwrapKey(env,id,wrapped);
      else result.legacy=true;
    }
    if(obj.etag!==data.etag)result.blob=await obj.text();
    return reply(result);
  }
  if(path==='/put'){
    if(data.schema!==2&&data.schema!==3)return fail('upgrade',426);
    if(!await quota('write'+hash,60,1))return fail('limit',429);
    if(typeof data.blob==='string' && data.blob.length>max)return fail('size',413);
    if(typeof data.blob!=='string'||data.blob.length<69||!data.blob.startsWith('MJS1.')||
       /[^A-Za-z0-9+/]/.test(data.blob.slice(5,data.blob.endsWith('==')?-2:data.blob.endsWith('=')?-1:undefined)))return fail('invalid');
    if(typeof data.etag!=='string'||data.etag.length>128)return fail('invalid');
    const options={onlyIf:data.etag?{etagMatches:data.etag}:new Headers({'If-None-Match':'*'})};
    if(data.etag){
      const current=await env.VAULT.head(key);
      if(!current||current.etag!==data.etag)return fail('conflict',409);
      if(current.customMetadata?.wrappedKey){
        if(data.schema!==3)return fail('upgrade',426);
        if(await unwrapKey(env,id,current.customMetadata.wrappedKey)!==data.backupKey)return fail('conflict',409);
      }
    }
    if(data.schema===3){
      if(!validKey(data.backupKey))return fail('invalid');
      options.customMetadata={wrappedKey:await wrapKey(env,id,data.backupKey)};
    }
    const obj=await env.VAULT.put(key,data.blob,options);
    return obj?reply({etag:obj.etag,size:obj.size,limit:max}):fail('conflict',409);
  }
  if(path==='/delete'){
    await env.VAULT.delete(key);
    await stmt('DELETE FROM sync_sessions WHERE id=?',id).run();
    return reply({ok:true});
  }
  return fail('route',404);
}
export default {
  async fetch(req,env){try{return await handle(req,env)}catch{return fail('unavailable',503)}},
  async scheduled(event,env){
    for(const table of ['sync_challenges','sync_sessions','sync_quotas'])await env.DB.prepare('DELETE FROM '+table+' WHERE expiry<=?').bind(now()).run();
  }
};
