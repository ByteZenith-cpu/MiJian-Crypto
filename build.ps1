$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 python -c "import app,lock_checks;lock_checks.run()"
 if ($LASTEXITCODE) {throw 'lock checks failed'}
 python -c "import app,group_checks,roster_checks;group_checks.run();roster_checks.run()"
 if ($LASTEXITCODE) {throw "group checks failed"}
 python -c "import reply_checks;reply_checks.run()"
 if ($LASTEXITCODE) {throw "reply checks failed"}
 python -c "import app,cloud_checks;cloud_checks.run()"
 if ($LASTEXITCODE) {throw "cloud checks failed"}
 python -c "import file_checks;file_checks.run()"
 if ($LASTEXITCODE) {throw "file checks failed"}
 python checks.py
 if ($LASTEXITCODE) {throw 'checks failed'}
 python -m PyInstaller --noconfirm --clean --paths desktop_app --onefile --windowed --distpath build/out --workpath build/tmp --specpath . --name MiJian --icon logo.ico --add-data 'logo.ico;.' --add-data 'logo.png;.' --collect-data tkinterdnd2 --collect-all winrt --collect-data pypinyin --hidden-import PIL._tkinter_finder --exclude-module PIL.ImageQt --exclude-module numpy --exclude-module matplotlib --exclude-module scipy --exclude-module IPython --exclude-module pytest --exclude-module cryptography --add-data "NOTICE.txt;." --exclude-module setuptools app.py
 if ($LASTEXITCODE) {throw 'PyInstaller failed'}
} finally {Pop-Location}
