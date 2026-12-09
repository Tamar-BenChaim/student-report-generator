; Inno Setup script for Student Report Generator.
; Built by scripts\build_installer.ps1 (or GitHub Actions), which passes /DAppVersion=x.y.z.
; Expects the PyInstaller folder build in dist\StudentReportGenerator\.

#ifndef AppVersion
  #define AppVersion "1.1.0"
#endif

#define AppName "Student Report Generator"
#define AppNameHe "מחולל דוחות לאסיפת הורים"
#define AppExe "StudentReportGenerator.exe"
#define SourceDir "..\dist\StudentReportGenerator"

[Setup]
; AppId identifies the program for upgrades and uninstall. Never change it.
AppId={{6B0F3C1E-8A52-4F7D-9C4B-2E7A1D5F9B30}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Tamar Ben Chaim
AppPublisherURL=https://github.com/Tamar-BenChaim/student-report-generator
DefaultDirName={autopf}\StudentReportGenerator
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Installs for the current user without administrator rights;
; the user can still choose "all users" if she has them.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist\installer
OutputBaseFilename=StudentReportGenerator-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE
#if FileExists(AddBackslash(SourcePath) + "..\assets\app.ico")
SetupIconFile=..\assets\app.ico
#endif

[Languages]
Name: "hebrew"; MessagesFile: "compiler:Languages\Hebrew.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
; Checked by default: the desktop shortcut is what the secretary will use.
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppNameHe}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppNameHe}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppNameHe}}"; Flags: nowait postinstall skipifsilent
