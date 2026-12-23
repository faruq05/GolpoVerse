; Inno Setup script for GolpoVerse (Companion, page and Chrome extension) (per-user install, no administrator rights needed).
; Build with build-installer.ps1, or: ISCC.exe /DAppVersion=0.1.0 GolpoVerse.iss

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{8F2C1E4A-6B1D-4C7E-9A41-5D2B7E0F3A11}
AppName=GolpoVerse
AppVersion={#AppVersion}
AppPublisherURL=https://github.com/faruq05/GolpoVerse
DefaultDirName={localappdata}\Programs\GolpoVerse
DefaultGroupName=GolpoVerse
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=out-installer
OutputBaseFilename=GolpoVerse-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=GolpoVerse {#AppVersion}
UninstallFilesDir={app}\uninstall
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "models"; Description: "Set up the language model and the voice now (downloads about 5 GB and needs Ollama)"; Flags: checkedonce
Name: "autostart"; Description: "Start GolpoVerse when I sign in to Windows"; Flags: unchecked
Name: "extension"; Description: "Help me add the GolpoVerse extension to Chrome (opens Chrome and the extension folder)"; Flags: checkedonce

[Files]
Source: "out\StoryVoiceCompanion\*"; DestDir: "{app}\companion"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "scripts\start.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "scripts\stop.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "scripts\open.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "scripts\setup.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\scripts\setup-speech.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\extension\dist\*"; DestDir: "{app}\extension"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE*"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\Open GolpoVerse"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\open.ps1"""
Name: "{group}\Start GolpoVerse"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\start.ps1"""
Name: "{group}\Stop GolpoVerse"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\stop.ps1"""
Name: "{group}\Set up GolpoVerse again"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\setup.ps1"""
Name: "{group}\Uninstall GolpoVerse"; Filename: "{uninstallexe}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "GolpoVerse"; ValueData: "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\start.ps1"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\setup.ps1"""; StatusMsg: "Setting up the language model and the voice..."; Flags: waituntilterminated; Tasks: models
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\start.ps1"""; Flags: runhidden nowait skipifsilent

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\scripts\stop.ps1"""; Flags: runhidden waituntilterminated; RunOnceId: "StopCompanion"

[Code]
procedure OpenExtensionPage();
var
  ResultCode: Integer;
begin
  // Opens Chrome and the extension folder. Chrome does not accept chrome:// pages from outside. Chrome only loads an unpacked extension
  // after the user chooses "Load unpacked" once, so the instructions are shown too.
  Exec('cmd.exe', '/c start "" chrome.exe', '', SW_HIDE, ewNoWait, ResultCode);
  Exec('explorer.exe', ExpandConstant('{app}') + '\extension', '', SW_SHOWNORMAL, ewNoWait, ResultCode);
  MsgBox('To add GolpoVerse to Chrome:' + #13#10 +
    '1. In Chrome, type chrome://extensions and turn on "Developer mode" (top right).' + #13#10 +
    '2. Click "Load unpacked" and choose the folder that just opened:' + #13#10 +
    '   ' + ExpandConstant('{app}') + '\extension' + #13#10 +
    '3. Select some text on any page, right-click, and choose "Listen with GolpoVerse".',
    mbInformation, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('extension') then
    OpenExtensionPage();
end;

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
    Answer := MsgBox('Also delete the downloaded models and GolpoVerse data (about 5 GB)?' + #13#10 + #13#10 +
      'Choose No to keep them, so a reinstall does not download them again.',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2);
    if Answer = IDYES then
      DelTree(ExpandConstant('{localappdata}\StoryVoice'), True, True, True);
  end;
end;
