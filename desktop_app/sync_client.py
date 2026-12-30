"""Authenticated sync HTTP requests and status translation."""
import json, network
from urllib.request import Request
from urllib.error import HTTPError
from http_transport import open_request
from i18n import lang
from snapshot_codec import Problem, check
URL='https://sync.mijian.fun/'
def request(path,c,**data):
    check(not network.blocked,'已禁止联网','Offline')
    from version import VERSION
    headers={'Content-Type':'application/json','User-Agent':'MiJian-Windows/'+VERSION,'Accept':'application/json'}
    if c.get('token'):headers['Authorization']='Bearer '+c['token']
    req=Request(URL+path,json.dumps(dict(email=c['email'],**data)).encode(),headers)
    try:
        with open_request(req,timeout=15) as r:
            return json.load(r)
    except HTTPError as e:
        try:reason=json.loads(e.read(1024)).get('error')
        except Exception:reason=None
        if e.code==403 and reason!='code':
            raise Problem(lang('服务拒绝访问（403），请检查网络及 Cloudflare 规则','Access denied (403). Check network and Cloudflare rules')) from None
        errors={401:('登录过期，请重新登录','Session expired. Sign in again'),
                403:('验证码无效或过期','Invalid or expired code'),
                409:('其他设备刚刚更新，请一分钟后重试','Conflict. Retry in one minute'),
                426:('请升级客户端后再同步','Update the app before syncing'),
                429:('请求过于频繁，请稍后再试','Rate limited. Please wait'),
                507:('共享空间已满，请联系管理员','Shared storage full. Contact administrator'),
                413:('超过云端容量，原备份与本地记录均已保留','Cloud quota exceeded. Local data and prior backup retained.')}
        raise Problem(lang(*errors.get(e.code,('服务不可用，请检查部署和邮箱','Check service deployment and email')))) from None
