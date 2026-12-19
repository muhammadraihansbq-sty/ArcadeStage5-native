[Setup]
AppName=AS5 PC Launcher
AppVersion=0.3.8.1
DefaultDirName={localappdata}\AS5 PC Launcher
DefaultGroupName=AS5 PC Launcher
PrivilegesRequired=lowest
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\AS5Launcher.exe
OutputBaseFilename=AS5Launcher-Port-Setup-0.3.8.1
OutputDir=installer
Compression=lzma
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Files]
Source: "dist\AS5Launcher.exe"; DestDir: "{app}"; Flags: ignoreversion
; Linux Loader runtime (32-bit) is bundled next to the 64-bit launcher.
Source: "..\linuxloader\runtime\*"; DestDir: "{app}\linuxloader\runtime"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\linuxloader\linuxloader.ini"; DestDir: "{app}\linuxloader"; Flags: ignoreversion
Source: "..\linuxloader\controls.ini"; DestDir: "{app}\linuxloader"; Flags: ignoreversion
Source: "..\linuxloader\card_guard.ps1"; DestDir: "{app}\linuxloader"; Flags: ignoreversion
Source: "..\linuxloader\timer_patch.ps1"; DestDir: "{app}\linuxloader"; Flags: ignoreversion
Source: "..\linuxloader\README_ID5.md"; DestDir: "{app}\linuxloader"; Flags: ignoreversion
Source: "..\linuxloader\LICENSE-linuxloader.txt"; DestDir: "{app}\linuxloader"; Flags: ignoreversion
Source: "README_PORT.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "dump-README.txt"; DestDir: "{app}\dump"; DestName: "README-DUMP.txt"; Flags: ignoreversion
Source: "..\Play_ID5.bat"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
Name: "{app}\dump"

[Icons]
Name: "{group}\AS5 PC Launcher"; Filename: "{app}\AS5Launcher.exe"
Name: "{group}\Initial D5 (Linux Loader)"; Filename: "{app}\Play_ID5.bat"; WorkingDir: "{app}"
Name: "{autodesktop}\AS5 PC Launcher"; Filename: "{app}\AS5Launcher.exe"

[Run]
Filename: "{app}\AS5Launcher.exe"; Description: "Launch AS5 PC Launcher"; Flags: nowait postinstall skipifsilent
