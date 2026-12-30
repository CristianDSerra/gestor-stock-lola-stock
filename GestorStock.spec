
a = Analysis(
    ['main.py'],
    pathex=['.'],
    datas=[
        ('assets', 'assets'),
        ('styles.qss', '.'),
        ('schema.sql', '.'),
        ('config.plantilla.ini', '.'),
    ],
    hiddenimports=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'PIL', 'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets',
              'PySide6.Qt3DCore', 'PySide6.QtQuick', 'PySide6.QtQml', 'PySide6.QtMultimedia', 'PySide6.QtCharts'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='GestorStock',
    console=False,
    icon='assets/icono.ico',
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='GestorStock')
