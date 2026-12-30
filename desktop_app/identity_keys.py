"""Key rotation and decryption with previous identities."""
from i18n import tr
import secrets
from Crypto.Protocol import DH
from message_codec import need, encode, decode, card, read


def rotate(self,*,keep_old):
    """Commit the protected account before making a new identity active."""
    previous=self.data.get('previous',[])+[self.data['key']] if keep_old else []
    need(len(previous)<=8,tr('最多保留 8 把旧密钥，请先处理旧密钥'))
    key=secrets.token_bytes(32)
    identity=DH.import_x25519_private_key(key)
    new_card=card(identity)
    need(new_card!=card(self.me),tr('生成失败，请重试'))
    groups={k:dict(v,local=v.get('local',card(self.me))) for k,v in self.data.get('groups',{}).items()}
    account=dict(self.data,key=encode(key),previous=previous,groups=groups)
    self.commit(account)
    return new_card


def forget_previous(self):
    account=dict(self.data,previous=[])
    self.commit(account)


def decrypt(self,s):
    try:body,sender=read(s,self.me)
    except ValueError:
        for old in reversed(self.data.get('previous',[])):
            try:
                body,sender=read(s,DH.import_x25519_private_key(decode(old)))
            except ValueError:continue
            return tr('旧密钥 · 请让对方更新名片  /  ')+self.author(sender),body
        raise
    return self.author(sender),body


def author(self,sender):
    if not sender:return tr('键盘消息 · 无法核验发件人')
    if sender==card(self.me):return tr('本机试读')
    for name,f in self.book.items():
        if f['card']==sender:return name+(tr(' · 已核对') if f['verified'] else tr(' · 安全码未核对'))
    return tr('陌生名片 · 身份未核对')
