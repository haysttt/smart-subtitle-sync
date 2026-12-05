; Windows installer for Smart Subtitle Sync (Inno Setup), built by GitHub Actions.
; Installs for the current user, no admin rights needed. Language follows Windows.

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
ShowLanguageDialog=auto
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
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "pt"; MessagesFile: "compiler:Languages\Portuguese.isl"

[CustomMessages]
en.AutoStart=Start Smart Subtitle Sync with Windows (recommended)
fr.AutoStart=Démarrer Smart Subtitle Sync avec Windows (recommandé)
es.AutoStart=Iniciar Smart Subtitle Sync con Windows (recomendado)
de.AutoStart=Smart Subtitle Sync mit Windows starten (empfohlen)
it.AutoStart=Avvia Smart Subtitle Sync con Windows (consigliato)
pt.AutoStart=Iniciar o Smart Subtitle Sync com o Windows (recomendado)

[Messages]
en.FinishedLabel=Smart Subtitle Sync is installed.%n%nLast step, only once: right-click its icon near the clock › "Copy the add-on address", then in Stremio › Add-ons, paste it (Ctrl+V) and click Install.
fr.FinishedLabel=Smart Subtitle Sync est installé.%n%nDernière étape, une seule fois : clic droit sur son icône près de l'horloge › « Copier l'adresse de l'add-on », puis dans Stremio › Extensions, colle l'adresse (Ctrl+V) et clique sur Installer.
es.FinishedLabel=Smart Subtitle Sync está instalado.%n%nÚltimo paso, solo una vez: clic derecho en su icono junto al reloj › «Copiar la dirección del add-on» y, en Stremio › Add-ons, pégala (Ctrl+V) y pulsa Instalar.
de.FinishedLabel=Smart Subtitle Sync ist installiert.%n%nLetzter Schritt, nur einmal: Rechtsklick auf das Symbol neben der Uhr › „Add-on-Adresse kopieren“, dann in Stremio › Add-ons einfügen (Strg+V) und auf Installieren klicken.
it.FinishedLabel=Smart Subtitle Sync è installato.%n%nUltimo passo, una sola volta: clic destro sull'icona vicino all'orologio › «Copia l'indirizzo dell'add-on», poi in Stremio › Add-on incollalo (Ctrl+V) e clicca su Installa.
pt.FinishedLabel=O Smart Subtitle Sync está instalado.%n%nÚltimo passo, só uma vez: clique direito no ícone junto ao relógio › «Copiar o endereço do add-on» e, no Stremio › Add-ons, cola-o (Ctrl+V) e clica em Instalar.

[Tasks]
Name: "autostart"; Description: "{cm:AutoStart}"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\SmartSubtitleSync\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; Start with Windows (same entry as the app's menu option).
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#AppName}"; ValueData: """{app}\{#AppExe}"""; Tasks: autostart
; Removed on uninstall, even if it was turned on from the app.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "{#AppName}"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "StopApp"
