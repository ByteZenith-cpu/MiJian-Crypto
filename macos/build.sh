#!/bin/bash
set -euo pipefail
arch=$(uname -m)
python -m pip install -r macos/requirements.txt
python macos/smoke.py
mkdir -p dist
python -c "from PIL import Image;Image.open('logo.png').convert('RGBA').resize((1024,1024)).save('dist/icon.icns')"
python -m PyInstaller --noconfirm --windowed --onedir --name MiJian --osx-bundle-identifier fun.mijian.desktop \
 --icon dist/icon.icns --add-data 'logo.png:.' --add-data 'NOTICE.txt:.' --collect-data pypinyin --hidden-import PIL._tkinter_finder \
 --exclude-module checks --exclude-module tkinter.test --exclude-module numpy app.py
app=dist/MiJian.app
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString 1.5.2" "$app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleVersion 1.5.2" "$app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :NSHighResolutionCapable bool true" "$app/Contents/Info.plist" || true
codesign --force --deep --sign - "$app"
codesign --verify --deep --strict "$app"
python macos/launch_test.py
mkdir -p dist/disk
ditto "$app" dist/disk/MiJian.app
ln -s /Applications dist/disk/Applications
cp macos/README.md dist/disk/README.txt
hdiutil create -volname MiJian -srcfolder dist/disk -format UDZO -ov "dist/MiJian-$arch.dmg"
hdiutil verify "dist/MiJian-$arch.dmg"
shasum -a 256 dist/*.dmg
