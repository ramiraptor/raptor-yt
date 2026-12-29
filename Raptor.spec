# -*- mode: python ; coding: utf-8 -*-
import shutil
import sys

from PyInstaller.utils.hooks import collect_all

IS_MAC = sys.platform == 'darwin'

datas = [('raptor.ico', '.')]
binaries = []
hiddenimports = []
for package in ('yt_dlp', 'yt_dlp_ejs'):
    tmp_ret = collect_all(package)
    datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

if IS_MAC:
    # Bundle the media tools inside the .app; PyInstaller also collects the
    # Homebrew libraries they link to. On Windows they are copied to bin\\ later.
    for tool in ('ffmpeg', 'ffprobe', 'deno'):
        tool_path = shutil.which(tool)
        if not tool_path:
            raise SystemExit(f'{tool} not found - run: brew install ffmpeg deno')
        binaries.append((tool_path, 'bin'))


a = Analysis(
    ['youtube_to_mp3_gui.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Raptor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=not IS_MAC,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['raptor.icns' if IS_MAC else 'raptor.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=not IS_MAC,
    upx_exclude=[],
    name='Raptor',
)

if IS_MAC:
    app = BUNDLE(
        coll,
        name='Raptor.app',
        icon='raptor.icns',
        bundle_identifier='org.raptorproject.raptor',
        version='2.0.0',
        info_plist={
            'CFBundleDisplayName': 'Raptor YouTube to MP3',
            'NSHighResolutionCapable': True,
        },
    )
