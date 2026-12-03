; Inno Setup 6 script for KeyClick. Built by packaging\windows\build.ps1.
; Per-user install (no admin prompt), Start menu entry, opens KeyClick when done.
#ifndef Version
  #define Version "1.0.3"
#endif

[Setup]
AppId={{8C3B2D57-6E1A-4F7C-9B0E-2A5D4C1F7E21}
AppName=KeyClick
AppVersion={#Version}
AppPublisher=KeyClick
AppPublisherURL=https://github.com/mooosakhan/keyclick
DefaultDirName={localappdata}\Programs\KeyClick
DefaultGroupName=KeyClick
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=KeyClick-Setup-{#Version}
SetupIconFile=..\build\keyclick.ico
UninstallDisplayIcon={app}\KeyClick.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Files]
Source: "..\dist\KeyClick\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\KeyClick"; Filename: "{app}\KeyClick.exe"
Name: "{autodesktop}\KeyClick"; Filename: "{app}\KeyClick.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Registry]
; KeyClick writes its own launch-at-login value; remove it when uninstalling.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "KeyClick"; ValueType: none; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\KeyClick.exe"; Description: "Open KeyClick"; Flags: nowait postinstall

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM KeyClick.exe /F"; Flags: runhidden; RunOnceId: "StopKeyClick"
