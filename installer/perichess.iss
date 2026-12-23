#define MyAppName "PeriChess"
#ifndef MyAppVersion
  #define MyAppVersion "1.0.0"
#endif
#define MyAppPublisher "PeriChess"
#define MyAppExeName "PeriChess.exe"
[Setup]
AppId={{A7A69D24-62D8-4F62-AE91-98D2C6C9B72B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\PeriChess
DefaultGroupName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=..\installer-output
OutputBaseFilename=PeriChess-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
SetupLogging=yes
[Files]
Source: "..\dist\PeriChess\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\PeriChess"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\PeriChess"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"
[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir PeriChess"; Flags: postinstall nowait skipifsilent
