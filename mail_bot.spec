# PyInstaller spec for the Outlook Web Mail Bot (Linux build).
# Build with:  pyinstaller mail_bot.spec
# Output:      dist/outlook-mail-bot  (single executable)

# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['mail_bot.py'],
    pathex=[],
    binaries=[],
    datas=[],
    # pynput loads its backend lazily; pull every platform backend in so the
    # frozen binary works on X11 systems without import errors.
    hiddenimports=[
        'pynput.keyboard._xorg',
        'pynput.mouse._xorg',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='outlook-mail-bot',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,   # GUI app; no terminal window
)
