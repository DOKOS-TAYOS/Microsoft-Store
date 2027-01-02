# -*- mode: python ; coding: utf-8 -*-
# Portable transcription of the reviewed step-11 private spec.
# No build was performed with this transcription. Use the exact source,
# Store hooks and reviewed freeze environment; do not invoke automatically.
import os
from pathlib import Path
import sysconfig

source_root = Path(os.environ["TT_SOURCE_ROOT"]).resolve(strict=True)
hook_root = Path(os.environ["TT_STORE_HOOK_ROOT"]).resolve(strict=True)
site_packages = Path(sysconfig.get_path("purelib")).resolve(strict=True)

from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_all

datas = [(str(source_root / 'src/data/contacts.json'), 'data'), (str(source_root / 'src/locales'), 'locales')]
binaries = [(str(site_packages / '_sounddevice_data/portaudio-binaries/libportaudio64bit.dll'), '_sounddevice_data/portaudio-binaries'), (str(site_packages / '_soundfile_data/libsndfile_x64.dll'), '_soundfile_data')]
hiddenimports = ['sounddevice', 'store_portaudio', 'matplotlib.backends.backend_tkagg', 'matplotlib.backends.backend_agg']
datas += collect_data_files('reportlab')
tmp_ret = collect_all('librosa')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    [str(source_root / 'src/store_main.py')],
    pathex=[str(source_root / 'src'), str(hook_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[str(hook_root / 'store_portaudio_hook.py')],
    excludes=['PIL.ImageMath', 'PIL._imagingmath'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='TransTools',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='TransTools',
)
