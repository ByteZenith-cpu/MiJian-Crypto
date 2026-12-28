"""Combine matching macOS wheel slices from PyPI for a Universal 2 build."""
from pathlib import Path
import subprocess as sp
import sysconfig
import tempfile
import sys
import importlib.metadata as md

def arch(path):
    return set(sp.check_output(['lipo','-archs',path],text=True).split())

site=Path(sysconfig.get_path('platlib'))
with tempfile.TemporaryDirectory() as temp:
    packages=['Pillow','zxing-cpp','pycryptodome']
    sp.run([sys.executable,'-m','pip','install','--no-deps','--only-binary=:all:','--target',temp,
            '--platform','macosx_11_0_arm64',*[p+'=='+md.version(p) for p in packages]], check=True)
    for rel in ('PIL','zxingcpp','Crypto'):
        for native in (site/rel).rglob('*'):
            if native.suffix not in ('.so','.dylib') or native.is_symlink() or 'arm64' in arch(native):continue
            other=Path(temp)/native.relative_to(site)
            if not other.exists():
                print('No matching arm slice:',native)
                continue
            out=native.with_suffix('.fat')
            if 'x86_64' in arch(other):
                out.write_bytes(other.read_bytes())
            else:
                sp.run(['lipo','-create',native,other,'-output',out],check=True)
            assert {'x86_64','arm64'} <= arch(out)
            out.replace(native)
