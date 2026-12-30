"""Three-way contact and group conflict resolution."""
from snapshot_codec import Problem, check, fingerprint
from i18n import lang
from message_codec import card, public
from contact_rules import norm, contact_email
def local_data(st,c):
    return dict(groups=st.data.get('groups',{}),book={n:dict(card=v['card'],email=v.get('email','')) for n,v in st.book.items()})

def merge(local,remote,base,kind):
    result={}
    for name in sorted(local.keys()|remote.keys()):
        a,b=local.get(name),remote.get(name)
        old=base.get(name)
        if a==b:value=a
        elif kind=='groups' and a and b:
            check(a['gid']==b['gid'] and a['owner']==b['owner'],'同名群冲突，请核对名单','Group name conflict')
            value,prior=sorted((a,b),key=lambda g:g['rev'],reverse=True)
            if value['rev']==prior['rev']:
                check(sorted(a['cards'])==sorted(b['cards']) and a['limit']==b['limit'] and a['name']==b['name'],'同版群名单冲突，请联系群主','Conflicting group roster')
                value=dict(value)
                for field in ('pending','known_rev'):
                    if field in prior:value[field]=max(value.get(field,0),prior[field])
            else:
                check(value['rev']>=max(prior.get('pending',0),prior.get('known_rev',0)),'请先读取群主最新名单','Read the latest roster first')
        elif old==fingerprint(a) or (not old and not a):value=b
        elif old==fingerprint(b) or (not old and not b):value=a
        else:raise Problem(lang('两台设备有冲突，请先核对：','Conflicting changes: ')+name[:48])
        if value is not None:
            if kind=='book':
                check(not a or a['card']==value['card'],'联系人公钥有变化，请手动核对','Contact key changed. Verify manually')
                if not (norm(name)==name and 0<len(name)<=48 and name.isprintable() and card(public(value['card']))==value['card']):raise ValueError()
                contact_email(value.get('email',''))
            result[name]=value
    return result
