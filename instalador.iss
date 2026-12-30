#define NombreApp "Gestor de Stock - Lola Stock"
#define Version   "2.1.5"
#define Exe       "GestorStock.exe"

#ifndef SALIDA
  #define Perfil GetEnv("USERPROFILE")
  #if DirExists(Perfil + "\Desktop")
    #define SALIDA Perfil + "\Desktop"
  #elif DirExists(Perfil + "\OneDrive\Desktop")
    #define SALIDA Perfil + "\OneDrive\Desktop"
  #elif DirExists(Perfil + "\OneDrive\Escritorio")
    #define SALIDA Perfil + "\OneDrive\Escritorio"
  #elif DirExists(Perfil + "\Escritorio")
    #define SALIDA Perfil + "\Escritorio"
  #else
    #define SALIDA "instalador"
  #endif
#endif

#ifndef OMITIR_PYTHON
  #if Exec("cmd.exe", "/c py -3 -m venv .venv || python -m venv .venv", SourcePath) != 0
    #error No se pudo crear el entorno virtual: instalá Python 3.10 o superior (marcando Add Python to PATH).
  #endif
  #if Exec("cmd.exe", "/c .venv\Scripts\python.exe -m pip install --upgrade pip", SourcePath) != 0
    #error Fallo al actualizar pip.
  #endif
  #if Exec("cmd.exe", "/c .venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-build.txt", SourcePath) != 0
    #error Fallo al instalar las dependencias de Python (revisá la conexión a internet).
  #endif
  #if Exec("cmd.exe", "/c .venv\Scripts\python.exe -m PyInstaller --noconfirm --clean GestorStock.spec", SourcePath) != 0
    #error Fallo al generar el programa con PyInstaller.
  #endif
#endif

[Setup]
AppId={{BF683995-1E38-4DEF-BCD7-663D5B51C7DA}
AppName={#NombreApp}
AppVersion={#Version}
AppVerName={#NombreApp} {#Version}
DefaultDirName={autopf}\{#NombreApp}
DefaultGroupName={#NombreApp}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir={#SALIDA}
OutputBaseFilename=GestorStock_LolaStock_Setup_{#Version}
SetupIconFile=assets\icono.ico
UninstallDisplayIcon={app}\{#Exe}
UninstallDisplayName={#NombreApp}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "icono"; Description: "Crear un acceso directo en el &Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\GestorStock\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#NombreApp}"; Filename: "{app}\{#Exe}"
Name: "{group}\Desinstalar {#NombreApp}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#NombreApp}"; Filename: "{app}\{#Exe}"; Tasks: icono

[Run]
Filename: "{app}\{#Exe}"; Description: "Abrir {#NombreApp} ahora"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and (not UninstallSilent()) then
  begin
    if MsgBox('¿Querés borrar también los datos del programa (usuarios, configuración y backups)?' + #13#10 +
              'Si más adelante lo volvés a instalar, empezará de cero (usuario admin, contraseña root).',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{userappdata}\GestorStock'), True, True, True);
  end;
end;
