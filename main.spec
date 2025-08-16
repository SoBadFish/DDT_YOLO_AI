# -*- mode: python ; coding: utf-8 -*-
import os
import glob
block_cipher = None

def collect_all_files(folder):
    """递归收集整个文件夹内的文件（保持原相对路径）"""
    files = []
    for f in glob.glob(os.path.join(folder, '**'), recursive=True):
        if os.path.isfile(f):
            files.append((f, os.path.relpath(f, '.')))
    return files

datas = []
# 模型权重
datas.append(('ddt.pt', '.'))
# YOLOv5 依赖文件夹
datas += collect_all_files('models')
datas += collect_all_files('utils')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'hubconf',
        'models.yolo'
        'torch',
        'torchvision',
        'numpy',
        'cv2',
        'ultralytics'
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='main',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='logo.ico'
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='main'
)
