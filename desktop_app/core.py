"""MiJian 1 wire compatibility and Windows user-bound state."""
import secrets
from Crypto.Protocol import DH
from local_storage import MAC, ROOT, protect, load_account, write_account
from message_codec import need, encode, decode, raw, digest, card, public, code, cipher, seal, read
from contact_rules import norm, contact_email, match
import contact_store, identity_keys


class State:
    def __init__(self,root=ROOT):
        root.mkdir(exist_ok=True,parents=True)
        self.path=root/('account.macos' if MAC else 'account.dpapi')
        if self.path.exists():
            self.data=load_account(self.path)
        else:
            self.data=dict(key=encode(secrets.token_bytes(32)),book={},auto=False,updates=True)
            self.save()
        self.me=DH.import_x25519_private_key(decode(self.data['key']))
        self.book=self.data['book']
    def _write(self,data):
        write_account(self.path, data)

    def commit(self, account):
        """Persist a prepared snapshot before publishing any new state."""
        book = account['book']
        identity = self.me
        if account['key'] != self.data['key']:
            identity = DH.import_x25519_private_key(decode(account['key']))
        self._write(account)
        self.data, self.book, self.me = account, book, identity

    def save(self):
        self._write(self.data)
    def contact_name(self, token):
        return contact_store.contact_name(self, token)
    def last_recipient(self):
        return contact_store.last_recipient(self)
    def remember(self, token):
        return contact_store.remember(self, token)
    def rotate(self, *, keep_old):
        return identity_keys.rotate(self, keep_old=keep_old)
    def forget_previous(self):
        return identity_keys.forget_previous(self)
    def replacement(self, name, s):
        return contact_store.replacement(self, name, s)
    def replace_card(self, name, s):
        return contact_store.replace_card(self, name, s)
    def edit_contact(self, old, name, email):
        return contact_store.edit_contact(self, old, name, email)
    def add(self, name, s, email=''):
        return contact_store.add(self, name, s, email)
    def open_private(self, token):
        return identity_keys.open_private(self, token)
    def decrypt(self, s):
        return identity_keys.decrypt(self, s)
    def author(self, sender):
        return identity_keys.author(self, sender)
