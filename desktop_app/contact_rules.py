"""Contact name, email and matching rules."""
import re, unicodedata
from i18n import tr
from message_codec import need
def norm(s):
    s=unicodedata.normalize('NFC',s).strip()
    return re.sub(r'(?<=[\u3400-\u9fff]) +(?=[\u3400-\u9fff])','',s)
def contact_email(value):
    need(isinstance(value,str),tr('请填写有效邮箱'))
    value=value.strip()
    if value:
        need(len(value)<=254 and re.fullmatch(r'[^@\s<>]+@[^@\s<>.]+(?:\.[^@\s<>.]+)+',value)
             and not any(unicodedata.category(ch).startswith('C') for ch in value),
             tr('请填写有效邮箱，例如 lin@example.com，或留空'))
    return value
def match(s,book):
    s=norm(s)
    if not s or '…' in s or '...' in s:return None
    names=[name for name in book if norm(name)==s]
    return names[0] if len(names)==1 else None
