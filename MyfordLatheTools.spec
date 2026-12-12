# PyInstaller spec: one-file, windowed (no console) build.
# Build with:  pyinstaller --noconfirm --clean MyfordLatheTools.spec

a = Analysis(
    ["run_app.py"],
    pathex=[],
    hiddenimports=[],
    excludes=["numpy", "matplotlib", "PIL"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="MyfordLatheTools",
    console=False,
    upx=False,
)
