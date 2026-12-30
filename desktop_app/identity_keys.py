"""Key rotation and decryption with previous identities."""
from i18n import tr
import secrets
from typing import NamedTuple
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


class PrivateMessage(NamedTuple):
    author: str
    body: str
    sender: str | None
    old_key: bool


def open_private(self, token):
    try:
        body, sender = read(token, self.me)
    except ValueError:
        for old in reversed(self.data.get('previous', [])):
            try:
                body, sender = read(token, DH.import_x25519_private_key(decode(old)))
            except ValueError:
                continue
            title = tr('旧密钥 · 请让对方更新名片  /  ') + self.author(sender)
            return PrivateMessage(title, body, sender, True)
        raise
    return PrivateMessage(self.author(sender), body, sender, False)


def decrypt(self, s):
    message = open_private(self, s)
    return message.author, message.body


def author(self,sender):
    if not sender:return tr('键盘消息 · 无法核验发件人')
    if sender==card(self.me):return tr('本机试读')
    for name,f in self.book.items():
        if f['card']==sender:return name+(tr(' · 已核对') if f['verified'] else tr(' · 安全码未核对'))
    return tr('陌生名片 · 身份未核对')
