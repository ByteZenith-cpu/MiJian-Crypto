#!/bin/bash
set -euo pipefail
arch=$(uname -m)
if [[ ${UNIVERSAL:-0} == 1 ]]; then
  arch=universal
  py=$(python -c 'import sys;print(sys.executable)')
  if ! lipo "$py" -verify_arch x86_64 arm64; then
    curl -fsSL --retry 3 https://www.python.org/ftp/python/3.12.10/python-3.12.10-macos11.pkg -o "$RUNNER_TEMP/python.pkg"
    pkgutil --check-signature "$RUNNER_TEMP/python.pkg" | grep -F 'Developer ID Installer: Python Software Foundation'
    sudo installer -pkg "$RUNNER_TEMP/python.pkg" -target /
    py=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12
    lipo "$py" -verify_arch x86_64 arm64
    export SSL_CERT_FILE=/etc/ssl/cert.pem
  fi
  "$py" -m venv .macenv
  source .macenv/bin/activate
fi
python -m pip install -r macos/requirements.txt
target=()
if [[ $arch == universal ]]; then
  python macos/universal.py
  target=(--target-architecture universal2)
fi
python macos/smoke.py
mkdir -p dist
python -c "from PIL import Image;Image.open('logo.png').convert('RGBA').resize((1024,1024)).save('dist/icon.icns')"
python -m PyInstaller ${target[@]+"${target[@]}"} --noconfirm --windowed --onedir --name MiJian --osx-bundle-identifier fun.mijian.desktop \
 --icon dist/icon.icns --add-data 'logo.png:.' --add-data 'NOTICE.txt:.' --collect-data pypinyin --hidden-import PIL._tkinter_finder \
 --paths desktop_app --exclude-module checks --exclude-module tkinter.test --exclude-module numpy app.py
app=dist/MiJian.app
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString 1.5.2" "$app/Contents/Info.plist"
plutil -replace CFBundleVersion -string 1.5.2 "$app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :NSHighResolutionCapable bool true" "$app/Contents/Info.plist" || true
codesign --force --deep --sign - "$app"
codesign --verify --deep --strict "$app"
if [[ $arch == universal ]]; then
  python - <<'PY'
import subprocess as sp
from pathlib import Path
for path in Path('dist/MiJian.app').rglob('*'):
    if path.is_symlink() or not path.is_file():continue
    with path.open('rb') as source:magic=source.read(4).hex()
    if magic in ('cffaedfe','cafebabe','cafebabf'):
        sp.run(['lipo',path,'-verify_arch','arm64','x86_64'],check=True)
PY
fi
python macos/launch_test.py
mkdir -p dist/disk
ditto "$app" dist/disk/MiJian.app
ln -s /Applications dist/disk/Applications
cp macos/README.md dist/disk/README.txt
hdiutil create -volname MiJian -srcfolder dist/disk -format UDZO -ov "dist/MiJian-$arch.dmg"
hdiutil verify "dist/MiJian-$arch.dmg"
shasum -a 256 dist/*.dmg
