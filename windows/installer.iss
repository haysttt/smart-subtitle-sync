; Installateur Windows de Smart Subtitle Sync (Inno Setup), compilé par GitHub Actions.
; Installe pour l'utilisateur courant, sans droits administrateur.

#define AppName "Smart Subtitle Sync"
#define AppExe "SmartSubtitleSync.exe"
#define AppVersion GetEnv("APP_VERSION")

[Setup]
AppId={{8F3C2B1E-6A4D-4E7B-9C21-5D0B7A3E9F14}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=haysttt
AppPublisherURL=https://github.com/haysttt/smart-subtitle-sync
AppSupportURL=https://github.com/haysttt/smart-subtitle-sync/issues
DefaultDirName={localappdata}\Programs\{#AppName}
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Smart-Subtitle-Sync-{#AppVersion}-Windows-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
CloseApplications=force

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
fr.AutoStart=Démarrer Smart Subtitle Sync avec Windows (recommandé)
en.AutoStart=Start Smart Subtitle Sync with Windows (recommended)

[Messages]
fr.FinishedLabel=Smart Subtitle Sync est installé.%n%nDernière étape, une seule fois : clic droit sur son icône près de l'horloge › « Copier l'adresse de l'add-on », puis dans Stremio › Extensions, colle l'adresse (Ctrl+V) et clique sur Installer.
en.FinishedLabel=Smart Subtitle Sync is installed.%n%nLast step, only once: right-click its icon near the clock › "Copier l'adresse de l'add-on" (copy add-on address), then in Stremio › Add-ons, paste it (Ctrl+V) and click Install.

[Tasks]
Name: "autostart"; Description: "{cm:AutoStart}"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\SmartSubtitleSync\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; Démarrage avec Windows (même entrée que l'option du menu de l'app).
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#AppName}"; ValueData: """{app}\{#AppExe}"""; Tasks: autostart
; Retirée à la désinstallation, même si elle a été activée depuis l'app.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "{#AppName}"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "StopApp"
