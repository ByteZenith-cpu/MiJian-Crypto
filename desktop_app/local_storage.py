"""Native account protection and default storage location."""
import ctypes as C, os, json
from pathlib import Path
from i18n import tr
import sys
MAC=sys.platform=='darwin'
ROOT=Path.home()/'Library/Application Support/MiJian' if MAC else Path(os.environ['LOCALAPPDATA'])/'MiJian'
def protect(data,unlock=False):
    if MAC:
        from mac_store import protect as mac_protect
        return mac_protect(data,unlock)
    class Blob(C.Structure):
        _fields_=[('size',C.c_ulong),('buf',C.c_void_p)]
    data=C.create_string_buffer(data)
    src=Blob(C.sizeof(data)-1,C.addressof(data)); dst=Blob()
    api=C.windll.crypt32.CryptUnprotectData if unlock else C.windll.crypt32.CryptProtectData
    if not api(C.byref(src),None,None,None,None,1,C.byref(dst)):
        raise OSError(tr('无法使用本机 Windows 用户身份保护数据'))
    try:return C.string_at(dst.buf,dst.size)
    finally:C.windll.kernel32.LocalFree(C.c_void_p(dst.buf))



def load_account(path):
    return json.loads(protect(path.read_bytes(), True))


def write_account(path, data):
    tmp=path.with_suffix('.tmp')
    blob=protect(json.dumps(data,ensure_ascii=False).encode())
    try:
        with tmp.open('wb') as out:
            out.write(blob)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
