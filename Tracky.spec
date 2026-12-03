# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

root = Path(SPECPATH)
if not (root / 'frontend/dist/index.html').is_file():
    raise SystemExit('Build the frontend before packaging Tracky.')

a = Analysis(
    [str(root / 'main.py')],
    pathex=[str(root)],
    binaries=[],
    datas=[
        (str(root / 'frontend/dist'), 'frontend/dist'),
        (str(root / 'assets/Tracky.ico'), 'assets'),
    ],
    hiddenimports=['pystray._win32', 'webview.platforms.winforms',
                   'webview.platforms.edgechromium', 'win32timezone', 'pywinauto.controls.uiawrapper', 'pywinauto.controls.uia_controls', 'comtypes.client'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='Tracky',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(root / 'assets/Tracky.ico'),
)
