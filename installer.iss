[Setup]
AppId={{6B1E5A3C-2D47-4F9A-9C1B-5A0E1B2C3D4E}
AppName=LIB Video Edit
AppVersion=1.2.0
AppPublisher=LIB
DefaultDirName={localappdata}\Programs\LIB Video Edit
DefaultGroupName=LIB Video Edit
PrivilegesRequired=lowest
OutputDir=C:\Users\cwt28\Documents\LIBVideo Edit\installer
OutputBaseFilename=LIBVideoEdit_Setup
SetupIconFile=C:\Users\cwt28\Documents\LIBVideo Edit\icon.ico
UninstallDisplayIcon={app}\LIBVideoEdit.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "바탕화면에 바로가기 만들기"; Flags: checkedonce

[Files]
Source: "C:\Users\cwt28\Documents\LIBVideo Edit\dist\LIBVideoEdit\*"; DestDir: "{app}"; Excludes: "settings.json"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\LIB Video Edit"; Filename: "{app}\LIBVideoEdit.exe"
Name: "{autodesktop}\LIB Video Edit"; Filename: "{app}\LIBVideoEdit.exe"; Tasks: desktopicon

[UninstallDelete]
Type: files; Name: "{app}\settings.json"
Type: files; Name: "{app}\presets.json"

[Run]
Filename: "{app}\LIBVideoEdit.exe"; Description: "LIB Video Edit 실행"; Flags: nowait postinstall skipifsilent
Filename: "{app}\LIBVideoEdit.exe"; Flags: nowait; Check: Relaunch

[Code]
function Relaunch: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;


