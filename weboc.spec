# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

block_cipher = None

# Get Python site-packages location
import site
site_packages = site.getsitepackages()[0]

# Get ttkbootstrap path
ttkbootstrap_path = Path(site_packages) / 'ttkbootstrap'

a = Analysis(
    ['weboc.py'],
    pathex=[],
    binaries=[],
    datas=[
('D:\\New folder (2)\\weboc-automation\\venv\\Lib\\site-packages\\ttkbootstrap', 'ttkbootstrap'),
],

    hiddenimports=[
        'ttkbootstrap',
        'ttkbootstrap.constants',
        'ttkbootstrap.themes',
        'ttkbootstrap.widgets',
        'ttkbootstrap.dialogs',
        'ttkbootstrap.style',
        'ttkbootstrap.colorutils',
        'ttkbootstrap.localization',
        'ttkbootstrap.validation',
        'ttkbootstrap.publisher',
        'ttkbootstrap.tooltip',
        'ttkbootstrap.window',
        'PIL',
        'PIL._tkinter_finder',
        'PIL.Image',
        'PIL.ImageTk',
        'selenium',
        'selenium.webdriver',
        'selenium.webdriver.common.by',
        'selenium.webdriver.chrome.service',
        'selenium.webdriver.chrome.options',
        'selenium.webdriver.support.ui',
        'webdriver_manager',
        'webdriver_manager.chrome',
        'pandas',
        'openpyxl',
        'xlsxwriter',
        'tkinter',
        'tkinter.ttk',
        'tkinter.messagebox',
        'tkinter.filedialog',
        '_tkinter',
        'gui',
        'util',
        'automation',
        'automation_function',
        'weboc',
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
    name='WebocScraper',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to True for debugging
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)