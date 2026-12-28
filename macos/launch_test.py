import subprocess,time,os
from pathlib import Path
assert os.getenv('GITHUB_ACTIONS')=='true'
p=subprocess.Popen(['dist/MiJian.app/Contents/MacOS/MiJian'])
try:
    for _ in range(40):
        time.sleep(.5)
        if p.poll()!=None:raise RuntimeError('bundle exited')
        if (Path.home()/'Library/Application Support/MiJian/account.macos').exists():break
    else:raise RuntimeError('no account created')
    time.sleep(4)
    assert p.poll() is None
finally:
    p.terminate()
    p.wait(timeout=15)
