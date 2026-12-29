from PyInstaller.utils.hooks import collect_all, collect_submodules

import json
from pathlib import Path
from PyInstaller.utils.win32.versioninfo import (
    VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable, StringStruct, VarFileInfo, VarStruct
)

package = json.loads(Path('package.json').read_text(encoding='utf-8'))
version = package['version']
numbers = tuple(map(int, version.split('.'))) + (0,)
info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers, fileType=1),
    kids=[
        StringFileInfo([StringTable('040904B0', [
            StringStruct('CompanyName', package['author']),
            StringStruct('ProductName', package['build']['productName']),
            StringStruct('FileDescription', 'Mikashara.ai backend'),
            StringStruct('FileVersion', version),
            StringStruct('ProductVersion', version),
        ])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])]),
    ],
)

hiddenimports = []
datas = []
binaries = []
for package in ('chromadb', 'langchain_core', 'langchain_ollama', 'langchain_text_splitters', 'ollama', 'pydantic', 'uvicorn'):
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ['backend/desktop_server.py'],
    pathex=['.'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['streamlit', 'flask', 'tkinter', 'matplotlib', 'pytest'],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='backend_server', console=True, version=info)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='backend_server')
