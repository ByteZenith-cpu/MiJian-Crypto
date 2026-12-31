"""Opt-in directory. The subprocess receives only the exact request fields."""
from version import VERSION
import math,json,multiprocessing as mp,re,time
from urllib.request import Request
from urllib.error import HTTPError
import network
from i18n import lang
from http_transport import open_request
from message_codec import code, card, public, raw, encode

URL='https://api.mijian.fun/v2/'
def request(path,data):
    if network.blocked:raise PermissionError()
    import sys
    if sys.platform=='darwin':
        import os,certifi
        os.environ['SSL_CERT_FILE']=certifi.where()
    req=Request(URL+path,json.dumps(data).encode(),{'Content-Type':'application/json','User-Agent':'MiJian/'+VERSION})
    try:response=open_request(req,timeout=12)
    except HTTPError as err:response=err
    with response:
        value=json.loads(response.read(2049))
        if not isinstance(value,dict):raise ValueError()
        if response.status!=200:return {'error':value.get('error','unavailable')}
        return value

def worker(pipe,path,data):
    try:pipe.send(request(path,data))
    except Exception:pipe.send({'error':'unavailable'})
    finally:pipe.close()

def verified_card(result,email):
    if type(result['expiry'])!=int or result['email']!=email or not time.time()<result['expiry']<=time.time()+181*86400:raise ValueError()
    token=card(public(result['pub']))
    if encode(raw(public(token)))!=result['pub']:raise ValueError()
    return token

def valid_email(email):
    local,_,domain=email.partition('@')
    return bool(len(email)<=254 and re.fullmatch(r'[a-z0-9_+%.-]{1,64}',local)
                and not local.startswith('.') and not local.endswith('.') and '..' not in email
                and '.' in domain and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',part)
                    for part in domain.split('.')))

def save_contact(st,email,token):
    if token==card(st.me):
        return None,lang('这是你自己的公钥，未添加。','This is your own key. Nothing added.')
    for name,person in st.book.items():
        if person.get('email','').lower()==email and person['card']!=token:
            return None,lang('该邮箱的公钥与本地记录不同，未覆盖。请通话核对后手动更新。','Key mismatch. Verify by phone before updating manually.')
    for name,person in st.book.items():
        if person['card']==token:
            return name,lang('已有相同公钥，保留原联系人：','Key already saved as ')+name
    name=email if len(email)<=48 else email[:22]+'…'+email[-25:]
    if name in st.book:
        return None,lang('已有同名联系人，未覆盖。请手动添加。','Name in use. Add manually.')
    st.add(name,token,email)
    return name,lang('已自动保存 · 未核对','Saved · Unverified')
