; The Windows installer (Inno Setup): the app, and the CLAP and VST3 plugins.
;   iscc /DVersion=0.4.0 packaging\desktop\tae-control.iss
; expects dist\Ouroboros TAE Control (from PyInstaller) and dist\plugins (TAE-Control.clap, TAE-Control.vst3)

[Setup]
AppId={{A2E65D0B-7C14-4F3A-9D28-6B0F41C9E73A}
AppName=Ouroboros TAE Control
AppVersion={#Version}
AppVerName=Ouroboros TAE Control {#Version}
AppPublisher=William Maitland
AppPublisherURL=https://williammaitland.net/apps.html#tae-control
AppSupportURL=https://github.com/anotherwildo/tae-control/issues
SourceDir=..\..
OutputDir=dist
OutputBaseFilename=Ouroboros-TAE-Control-{#Version}-Windows-Setup
DefaultDirName={autopf}\Ouroboros TAE Control
DefaultGroupName=Ouroboros TAE Control
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Ouroboros TAE Control.exe
SetupIconFile=build\tae-control.ico
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
MinVersion=10.0.17763
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Types]
Name: "full"; Description: "The app and the plugins"
Name: "custom"; Description: "Choose what to install"; Flags: iscustom

[Components]
Name: "app"; Description: "Ouroboros TAE Control app"; Types: full custom
Name: "clap"; Description: "CLAP plugin (for DAWs that use CLAP)"; Types: full custom
Name: "vst3"; Description: "VST3 plugin (most DAWs)"; Types: full custom

[Tasks]
Name: "desktopicon"; Description: "Add a desktop shortcut"; Components: app; Flags: unchecked

[InstallDelete]
; an update replaces the app's own files, so none are left over from the old version
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\Ouroboros TAE Control\*"; DestDir: "{app}"; Components: app; Flags: recursesubdirs ignoreversion
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "plugin\LICENSE-GPL-3.0"; DestDir: "{app}"; DestName: "LICENSE-plugins.txt"; Components: clap vst3; Flags: ignoreversion
Source: "dist\plugins\TAE-Control.clap"; DestDir: "{commoncf64}\CLAP"; Components: clap; Flags: ignoreversion
Source: "dist\plugins\TAE-Control.vst3\*"; DestDir: "{commoncf64}\VST3\TAE-Control.vst3"; Components: vst3; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Ouroboros TAE Control"; Filename: "{app}\Ouroboros TAE Control.exe"; Components: app
Name: "{autodesktop}\Ouroboros TAE Control"; Filename: "{app}\Ouroboros TAE Control.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Ouroboros TAE Control.exe"; Description: "Open Ouroboros TAE Control"; Components: app; Flags: nowait postinstall skipifsilent
