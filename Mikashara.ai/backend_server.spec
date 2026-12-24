from PyInstaller.utils.hooks import collect_all, collect_submodules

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
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='backend_server', console=True)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='backend_server')
