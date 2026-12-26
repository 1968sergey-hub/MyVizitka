[Setup]
AppId={{CC80CB2F-FFCA-45A8-A964-44B6E050AD10}
AppName=MyVizitka Professional
AppVersion=1.0.0
AppPublisher=MyVizitka
DefaultDirName={localappdata}\Programs\MyVizitka
DefaultGroupName=MyVizitka
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=release
OutputBaseFilename=MyVizitka_1.0_Setup_x64
SetupIconFile=MyVizitka.ico
UninstallDisplayIcon={app}\MyVizitka.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
[Files]
Source: "dist\MyVizitka\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\MyVizitka"; Filename: "{app}\MyVizitka.exe"
Name: "{autodesktop}\MyVizitka"; Filename: "{app}\MyVizitka.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\MyVizitka.exe"; Description: "{cm:LaunchProgram,MyVizitka}"; Flags: nowait postinstall skipifsilent
