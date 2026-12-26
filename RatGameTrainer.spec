# -*- mode: python ; coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path

root = Path(SPECPATH)
src = root / 'src'
a = Analysis(
    [str(src / 'trainer.py')],
    pathex=[str(src)],
    datas=[(str(src / 'agent.js'), '.'), (str(src / 'RatExplore25.dll'), '.'), (str(root / 'LICENSE'), '.')],
    excludes=['tkinter', 'numpy', 'matplotlib', 'IPython', 'scipy', 'pandas'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='RatGameTrainer', console=False, upx=False,
    icon=str(root / 'previews' / 'icon.png'),
)
