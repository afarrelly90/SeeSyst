# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for SeeSyst application
"""

import glob

from PyInstaller.utils.hooks import collect_all

np_datas, np_binaries, np_hidden = collect_all('numpy')
pg_datas, pg_binaries, pg_hidden = collect_all('pyqtgraph')

a = Analysis(
    ['main.py'],
    pathex=[],
    # LibreHardwareMonitorLib 0.9.6 (PawnIO, no WinRing0) and its .NET Framework dependencies.
    binaries=[(path, 'app/lib') for path in sorted(glob.glob('app/lib/*.dll'))] + np_binaries + pg_binaries,
    datas=[
        ('app/themes', 'app/themes'),
        ('icons', 'icons'),
        ('ui', 'ui'),
        ('app/updater/install.ps1', 'app/updater'),
        # Official signed PawnIO installer, run only after the user agrees.
        ('app/drivers/PawnIO_setup.exe', 'app/drivers'),
    ] + np_datas + pg_datas,
    hiddenimports=[
        'PySide6',
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'encodings',
        'encodings.idna',
        'stringprep',
        'clr',
        'clr_loader',
        'pynvml',
        'pyqtgraph',
        'pywintypes',
        'pythoncom',
        'win32file',
        'win32security',
        'win32com.shell.shell',
        'truststore',
        'truststore._windows',
    ] + np_hidden + pg_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludedimports=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SeeSyst',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icons/SeeSyst.png',
    manifest='app.manifest',
)
