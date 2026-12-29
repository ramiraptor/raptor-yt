; Inno Setup script for Raptor — self-contained installer.
; Build:  ISCC.exe raptor.iss
; Expects the PyInstaller output in dist\Raptor\ (with bundled tools in dist\Raptor\bin\).

#define MyAppName "Raptor YouTube to MP3"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "Raptor Project"
#define MyAppExeName "Raptor.exe"

[Setup]
AppId={{A7C64F2B-9D31-4E8A-B5F0-3C2E71D04A17}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Raptor
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Per-user install: no admin rights / UAC prompt needed.
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Raptor-Setup
SetupIconFile=raptor.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Shortcuts from v1.x were named just "Raptor" — remove them on upgrade.
Type: files; Name: "{autoprograms}\Raptor.lnk"
Type: files; Name: "{autodesktop}\Raptor.lnk"

[Files]
Source: "dist\Raptor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
