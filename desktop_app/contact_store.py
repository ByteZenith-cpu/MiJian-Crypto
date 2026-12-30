"""Contact edits and last recipient on the supplied account."""
from i18n import tr
import unicodedata
from message_codec import need, card, public
from contact_rules import norm, contact_email


def contact_name(self, token):
    return next((name for name, entry in self.book.items() if entry['card'] == token), None)


def last_recipient(self):
    token=self.data.get('last_recipient')
    if token:
        return contact_name(self, token)


def remember(self,token):
    if self.data.get('last_recipient')==token:return
    account=dict(self.data,last_recipient=token)
    self.commit(account)


def replacement(self,name,s):
    need(name in self.book,tr('请重新选择联系人'))
    token=card(public(s))
    need(token!=card(self.me),tr('请使用对方的名片'))
    need(token!=self.book[name]['card'],tr('这张名片没有变化'))
    need(all(f['card']!=token for f in self.book.values()),tr('这张名片已由其他联系人使用'))
    return token


def replace_card(self,name,s):
    token=self.replacement(name,s)
    book=dict(self.book)
    book[name]=dict(book[name],card=token,verified=False)
    account=dict(self.data,book=book)
    if self.last_recipient()==name:account.pop('last_recipient',None)
    self.commit(account)


def edit_contact(self,old,name,email):
    name=norm(name)
    need(old in self.book and (old==name or name not in self.book),tr('请填写唯一的姓名或备注'))
    need(name and len(name)<=48 and not any(unicodedata.category(c).startswith('C') for c in name),tr('请填写清晰、唯一的姓名或备注'))
    book=dict(self.book)
    book[name]=dict(book.pop(old),email=contact_email(email))
    account=dict(self.data,book=book)
    self.commit(account)


def add(self,name,s,email=''):
    name=norm(name)
    need(name and len(name)<=48 and not any(unicodedata.category(c).startswith('C') for c in name),tr('请填写清晰、唯一的姓名或备注'))
    c=card(public(s))
    need(c!=card(self.me),tr('这是你自己的名片。试用请点「单机体验」'))
    need(name not in self.book and all(f['card']!=c for f in self.book.values()),tr('已有同名联系人或相同公钥，请先检查通讯录'))
    book=dict(self.book)
    book[name]=dict(card=c,verified=False,email=contact_email(email))
    account=dict(self.data,book=book)
    self.commit(account)
