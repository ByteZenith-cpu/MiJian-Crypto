// MiJian public key directory. No private keys or plaintext email addresses in D1.
const headers = {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'};
const reply = (data,status=200) => Response.json(data,{status,headers});
const fail = (error,status=400) => reply({error},status);
const encode = s => new TextEncoder().encode(s);
const hex = b => Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,'0')).join('');
const now = () => Math.floor(Date.now()/1000);
const lifetime = 180*86400;
const site = 'https://mijian.fun';
const cors = {'Access-Control-Allow-Origin':site,'Access-Control-Allow-Methods':'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers':'Content-Type','Vary':'Origin'};

async function verifyWeb(token,action,env) {
  if(!env.TURNSTILE_SECRET || typeof token!=='string' || !token || token.length>2048)return false;
  const body=new URLSearchParams({secret:env.TURNSTILE_SECRET,response:token});
  const response=await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify',{method:'POST',body});
  if(!response.ok)return false;
  const check=await response.json();
  return check.success===true && check.hostname==='mijian.fun' && check.action===action;
}
function upgrade(){
  return reply({error:'upgrade',message:'请升级密笺以使用 180 天公钥目录。Please update MiJian.'},409);
}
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
function validKey(s) {
  if(typeof s!=='string' || !/^[a-zA-Z0-9+/]{43}=$/.test(s))return false;
  const bytes=atob(s);
  return btoa(bytes)===s && [...bytes].some(c=>c.charCodeAt(0)!==0);
}
async function clean(db) {
  const t=now();
  await db.batch(['challenges','quotas','directory'].map(table=>
    db.prepare('DELETE FROM '+table+' WHERE expiry<=?').bind(t)));
}
async function handle(req,env,ctx) {
  const url=new URL(req.url);
  if(!env.DB || !env.DIRECTORY_SECRET || env.DIRECTORY_SECRET.length<32 ||
    !env.BREVO_API_KEY || !env.FROM_EMAIL)return fail('config',503);
  if(url.pathname==='/health' && req.method==='GET'){
    await env.DB.prepare('SELECT id FROM directory LIMIT 1').first();
    return reply({service:'mijian-directory',version:2});
  }
  const route=/^\/v([12])\/(web|web\/request|web\/confirm|request|confirm|lookup)$/.exec(url.pathname);
  if(!route || url.search)return fail('route',404);
  const [,version,path]=route;
  const web=path.startsWith('web');
  const operation=path==='web'?'lookup':path.split('/').pop();
  if(web){
    if(req.headers.get('Origin')!==site)return fail('origin',403);
    if(req.method==='OPTIONS')return new Response(null,{status:204});
    if(!env.TURNSTILE_SITE_KEY || !env.TURNSTILE_SECRET)return fail('config',503);
    if(req.method==='GET' && path==='web')return reply({sitekey:env.TURNSTILE_SITE_KEY,management:true,version:Number(version)});
  }else if(req.headers.has('Origin'))return fail('origin',403);
  if(req.method!=='POST')return fail('route',404);
  if(req.headers.get('content-type')?.split(';')[0]!=='application/json' ||
    !(Number(req.headers.get('content-length'))<=(web?4096:1024)) || !req.headers.has('content-length'))return fail('invalid');
  let data;
  try {data=await req.json()} catch{return fail('invalid')}
  if(typeof data?.email!=='string')return fail('invalid');
  const email=data.email.trim().toLowerCase();
  if(!validEmail(email))return fail('email');
  const db=env.DB,t=now();
  const stmt=(sql,...args)=>db.prepare(sql).bind(...args);
  const secret=await crypto.subtle.importKey('raw',encode(env.DIRECTORY_SECRET),{name:'HMAC',hash:'SHA-256'},false,['sign']);
  const digest=async (...fields)=>hex(await crypto.subtle.sign('HMAC',secret,encode(JSON.stringify(fields))));
  const id=await digest('mail',email);
  const ip=await digest('ip',req.headers.get('CF-Connecting-IP')||'unknown');
  async function quota(key,secs,limit) {
    const result=await stmt('INSERT INTO quotas(id,n,expiry) VALUES(?,1,?) ON CONFLICT(id) DO UPDATE SET n=CASE WHEN expiry<=? THEN 1 ELSE n+1 END,expiry=CASE WHEN expiry<=? THEN ? ELSE expiry END WHERE expiry<=? OR n<? RETURNING n',
      key,t+secs,t,t,t+secs,t,limit).first();
    return !!result;
  }
  if(!await quota('all'+ip,3600,60))return fail('limit',429);
  if(web && !await verifyWeb(data.token,operation==='lookup'?'lookup':'manage_key',env))
    return fail('challenge',403);
  if(operation==='lookup'){
    const row=await stmt('SELECT pub,expiry FROM directory WHERE id=? AND expiry>?',id,t).first();
    if(version==='1' && row && row.expiry>t+31*86400)return upgrade();
    return row?reply({email,...row}):fail('missing',404);
  }
  const {action,pub}=data;
  if(!(action==='publish' && validKey(pub)) && !(action==='revoke' && pub===''))return fail('invalid');
  if(version==='1' && action==='publish')return upgrade();
  const proof=code=>version==='1' ? digest('challenge',id,action,pub,code)
    : digest('challenge','v2',id,action,pub,code);
  if(operation==='request'){
    if(!await quota('request'+ip,3600,10)||!await quota('wait'+id,60,1)||
       !await quota('mail'+id,86400,5)||!await quota('daily',86400,200))return fail('limit',429);
    const code=randomCode();
    const auth=await proof(code);
    await stmt('INSERT OR REPLACE INTO challenges(id,proof,tries,expiry) VALUES(?,?,0,?)',id,auth,t+600).run();
    const op=action==='publish'?'发布或替换公钥，有效期 180 天 / Publish or replace a key for 180 days\n'+pub:'撤销公钥 / Revoke a key';
    const res=await fetch('https://api.brevo.com/v3/smtp/email',{
      method:'POST',redirect:'error',signal:AbortSignal.timeout(9000),
      headers:{'content-type':'application/json','api-key':env.BREVO_API_KEY},
      body:JSON.stringify({sender:{email:env.FROM_EMAIL,name:'MiJian'},to:[{email}],
        subject:'密笺 · MiJian verification code',
        textContent:op+'\n\n验证码 / Code: '+code+'\n\n10 分钟有效。仅在本人发起的密笺窗口输入。请勿转发，非本人操作请忽略。\nExpires in 10 minutes. Never share this code. Ignore this message if you did not request it.'})
    });
    if(!res.ok){
      await stmt('DELETE FROM challenges WHERE id=? AND proof=?',id,auth).run();
      return fail('mail',502);
    }
    return reply({sent:true});
  }
  if(typeof data.code!=='string'||!/^\d{8}$/.test(data.code))return fail('code');
  const auth=await proof(data.code);
  // A single D1 batch makes the mutation and one-time code consumption atomic.
  const valid='SELECT 1 FROM challenges WHERE id=? AND proof=? AND expiry>? AND tries<5';
  const change=action==='publish'
    ?stmt('INSERT OR REPLACE INTO directory(id,pub,expiry) SELECT ?,?,? WHERE EXISTS ('+valid+')',id,pub,t+lifetime,id,auth,t)
    :stmt('DELETE FROM directory WHERE id=? AND EXISTS ('+valid+')',id,id,auth,t);
  const [,used]=await db.batch([change,
    stmt('DELETE FROM challenges WHERE id=? AND proof=? AND expiry>? AND tries<5 RETURNING id',id,auth,t),
    stmt('UPDATE challenges SET tries=tries+1 WHERE id=? AND tries<5',id)]);
  if(!used.results.length)return fail('code',403);
  return reply({action,expiry:action==='publish'?t+lifetime:0});
}
export default {
  async fetch(request,env,ctx){
    let result;
    try{result=await handle(request,env,ctx)}catch{result=fail('unavailable',503)}
    if(request.headers.get('Origin')===site && /^\/v[12]\/web/.test(new URL(request.url).pathname)){
      for(const [name,value] of Object.entries(cors))result.headers.set(name,value);
    }
    return result;
  },
  async scheduled(event,env){await clean(env.DB)}
};
