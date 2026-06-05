# -*- mode: python ; coding: utf-8 -*-
# Copyright (c) 2026 Fabian Kossmann.
# Source code authored by Fabian Kossmann and released under the MIT License.


a = Analysis(
    ['run.py'],
    pathex=['src'],
    binaries=[],
    datas=[
        ('ressources/flashcardpilot.ico', 'ressources'),
        ('ressources/flashcardpilot_logo.svg', 'ressources'),
        ('ressources/flashCards', 'ressources/flashCards'),
    ],
    hiddenimports=[],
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
    a.binaries,
    a.datas,
    [],
    name='flashcardpilot',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['ressources/flashcardpilot.ico'],
)
