; Inno Setup script for the StoryVoice Companion (per-user install, no administrator rights needed).
; Build with build-installer.ps1, or: ISCC.exe /DAppVersion=0.1.0 StoryVoice.iss

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{8F2C1E4A-6B1D-4C7E-9A41-5D2B7E0F3A11}
AppName=StoryVoice
AppVersion={#AppVersion}
AppPublisherURL=https://github.com/faruq05/GolpoVerse
DefaultDirName={localappdata}\Programs\StoryVoice
DefaultGroupName=StoryVoice
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=out-installer
OutputBaseFilename=StoryVoice-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=StoryVoice {#AppVersion}
UninstallFilesDir={app}\uninstall
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "models"; Description: "Set up the language model and the voice now (downloads about 5 GB and needs Ollama)"; Flags: checkedonce
Name: "autostart"; Description: "Start StoryVoice when I sign in to Windows"; Flags: unchecked

[Files]
Source: "out\StoryVoiceCompanion\*"; DestDir: "{app}\companion"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "scripts\start.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "scripts\stop.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "scripts\open.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "scripts\setup.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\scripts\setup-speech.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\LICENSE*"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\Open StoryVoice"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\open.ps1"""
Name: "{group}\Start the Companion"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\start.ps1"""
Name: "{group}\Stop the Companion"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\stop.ps1"""
Name: "{group}\Set up models again"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\setup.ps1"""
Name: "{group}\Uninstall StoryVoice"; Filename: "{uninstallexe}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "StoryVoice"; ValueData: "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\start.ps1"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\setup.ps1"""; StatusMsg: "Setting up the language model and the voice..."; Flags: waituntilterminated; Tasks: models

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\stop.ps1"""; Flags: runhidden waituntilterminated; RunOnceId: "StopCompanion"

[Code]
procedure StopCompanion();
var
  ResultCode: Integer;
begin
  Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' +
    ExpandConstant('{app}') + '\scripts\stop.ps1"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopCompanion();
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Answer: Integer;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    // Models and the user's data are kept unless the user asks for them to go.
    Answer := MsgBox('Also delete the downloaded models and StoryVoice data (about 5 GB)?' + #13#10 + #13#10 +
      'Choose No to keep them, so a reinstall does not download them again.',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2);
    if Answer = IDYES then
      DelTree(ExpandConstant('{localappdata}\StoryVoice'), True, True, True);
  end;
end;
