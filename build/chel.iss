; Chel's installer, made by build/build.py from build/out/Chel. Inno Setup 6.
; Only for you (no admin), in your own Programs folder. Her memories, settings and downloaded parts are in
; %LOCALAPPDATA%\Chel; the uninstaller asks whether they go too (see [Code]).

#ifndef Version
  #define Version "0.1.0"
#endif

[Setup]
AppId={{6C2E4F0A-8B1D-4E57-9A3C-C4E15E1A0C11}
AppName=Chel
AppVersion={#Version}
AppPublisher=Umar Abdullaev
DefaultDirName={localappdata}\Programs\Chel
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputBaseFilename=Chel-Setup-{#Version}
SetupIconFile=out\Chel\chel.ico
UninstallDisplayIcon={app}\chel.ico
UninstallDisplayName=Chel
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; She is running: Setup asks you to quit her first (Settings, Quit Chel)
AppMutex=Chel is running
CloseApplications=no

[Files]
Source: "out\Chel\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; an update starts clean, so no old code is left behind
Type: filesandordirs; Name: "{app}\code"
Type: filesandordirs; Name: "{app}\python"

[Icons]
Name: "{userprograms}\Chel"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\code\chel.py"""; WorkingDir: "{app}"; IconFilename: "{app}\chel.ico"

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\code\chel.py"""; WorkingDir: "{app}"; Description: "Start Chel"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\code"
Type: filesandordirs; Name: "{app}\python"

[Code]
{ Uninstalling: her program, the Start menu entry, "Start with Windows" and her leftover search folders always go.
  Everything she saved (memories, settings, the shelf, the clipboard history, her downloaded parts, the Google sign-in)
  goes too if you say yes, so the PC is as before. A silent uninstall keeps it, unless /DELETEDATA is given. }

function DataFolder(): String;
begin
  Result := GetEnv('CHEL_HOME');
  if Result = '' then
    Result := ExpandConstant('{localappdata}\Chel');
end;

function WantsDataGone(): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/DELETEDATA') = 0 then
      Result := True;
  if not Result and not UninstallSilent and DirExists(DataFolder()) then
    Result := MsgBox('Also delete everything Chel saved?' + #13#10#13#10 +
                     'Her memories, your settings, the shelf, the clipboard history, your Google sign-in and her ' +
                     'downloaded parts (they can be several GB).' + #13#10#13#10 +
                     'Choose No to keep them for when you install her again.',
                     mbConfirmation, MB_YESNO) = IDYES;
end;

procedure DeleteSearchFolders();
var
  Found: TFindRec;
  Temp: String;
begin
  Temp := ExpandConstant('{%TEMP}');
  if FindFirst(Temp + '\chel-edge-*', Found) then
  begin
    try
      repeat
        DelTree(Temp + '\' + Found.Name, True, True, True);
      until not FindNext(Found);
    finally
      FindClose(Found);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Code: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    if WantsDataGone() then
    begin
      { only a folder that is hers: with CHEL_HOME it could be any folder }
      if (CompareText(ExtractFileName(DataFolder()), 'Chel') = 0) or FileExists(DataFolder() + '\settings.json') then
        DelTree(DataFolder(), True, True, True);
      Exec(ExpandConstant('{sys}\cmdkey.exe'), '/delete:Chel/Google', '', SW_HIDE, ewWaitUntilTerminated, Code);
    end;
  end;
  if CurUninstallStep = usPostUninstall then
  begin
    { "Start with Windows" (code\startup.py), and Task Manager's switch for it }
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Chel');
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run', 'Chel');
    DeleteSearchFolders();
    DelTree(ExpandConstant('{app}'), True, True, True);  { what she made in there herself, like __pycache__ }
  end;
end;
