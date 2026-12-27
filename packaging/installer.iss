[Setup]
AppId={{B7C1F0A4-6E2D-4C39-9B7E-3F5A1D8C2E10}
AppName=Tradutor Twitch
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\TradutorTwitch
DefaultGroupName=Tradutor Twitch
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=TradutorTwitch-Setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\TradutorTwitch.exe
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Files]
Source: "..\dist\TradutorTwitch\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Tradutor Twitch"; Filename: "{app}\TradutorTwitch.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Tradutor Twitch"; Filename: "{app}\TradutorTwitch.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\TradutorTwitch.exe"; Description: "Abrir o Tradutor Twitch agora"; Flags: nowait postinstall skipifsilent
