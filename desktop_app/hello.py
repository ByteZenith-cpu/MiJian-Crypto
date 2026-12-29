"""Windows desktop UserConsentVerifier. Only Verified (0) is success."""
import ctypes as c
import uuid,time

P=c.c_void_p
I=c.c_int32
runtime='Windows.Security.Credentials.UI.UserConsentVerifier'
def guid(value):
    return c.create_string_buffer(uuid.UUID(str(value)).bytes_le,16)

def call(obj,index,*types):
    table=c.cast(obj,c.POINTER(c.POINTER(P))).contents
    fn=c.WINFUNCTYPE(I,P,*types)(table[index])
    return lambda *args:fn(obj,*args)

def check(hr):
    if hr<0:raise OSError(hr)

def verify(hwnd,message):
    api=c.WinDLL('combase')
    check(api.RoInitialize(1))
    factory,operation,status=P(),P(),P()
    strings=[]
    def string(s):
        handle=P()
        check(api.WindowsCreateString(c.c_wchar_p(s),len(s.encode('utf-16-le'))//2,c.byref(handle)))
        strings.append(handle)
        return handle
    try:
        iid=guid('39e050c3-4e74-441a-8dc0-b81104df949c')
        check(api.RoGetActivationFactory(string(runtime),iid,c.byref(factory)))
        # WinRT parameterized IID for IAsyncOperation<UserConsentVerificationResult>.
        signature='pinterface({9fc2b0bb-e446-44e2-aa61-9cab8f636af2};enum(Windows.Security.Credentials.UI.UserConsentVerificationResult;i4))'
        result_id=guid(uuid.uuid5(uuid.UUID('11f47ad5-7b73-42c0-abae-878b1e16adee'),signature))
        check(call(factory,6,P,P,P,P)(hwnd,string(message),result_id,c.byref(operation)))
        check(call(operation,0,P,P)(guid('00000036-0000-0000-c000-000000000046'),c.byref(status)))
        end=time.monotonic()+90
        while time.monotonic()<end:
            state=I(-1)
            check(call(status,7,P)(c.byref(state)))
            if state.value:
                if state.value!=1:return False
                result=I(-1)
                check(call(operation,8,P)(c.byref(result)))
                return result.value==0
            time.sleep(.1)
        call(status,9)()
        return False
    finally:
        for obj in (status,operation,factory):
            if obj:call(obj,2)()
        for item in strings:api.WindowsDeleteString(item)
        api.RoUninitialize()
