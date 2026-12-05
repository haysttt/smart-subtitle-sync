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
en.AutoStart=Start Smart Sync when Windows starts (recommended): it waits in the background and turns on by itself whenever you open Stremio
fr.AutoStart=Lancer Smart Sync au démarrage de Windows (recommandé) : il attend en arrière-plan et s'active tout seul dès que tu ouvres Stremio
es.AutoStart=Abrir Smart Sync al iniciar Windows (recomendado): espera en segundo plano y se activa solo cada vez que abres Stremio
de.AutoStart=Smart Sync beim Windows-Start öffnen (empfohlen): es wartet im Hintergrund und schaltet sich ein, sobald du Stremio öffnest
it.AutoStart=Avvia Smart Sync all'avvio di Windows (consigliato): resta in attesa e si attiva da solo quando apri Stremio
pt.AutoStart=Abrir o Smart Sync ao iniciar o Windows (recomendado): fica à espera e ativa-se sozinho sempre que abres o Stremio

[Messages]
en.FinishedLabel=Smart Subtitle Sync is installed.%n%nLast step, only once: right-click its icon near the clock › "Copy the add-on link". Then in Stremio › Add-ons › Add add-on, paste the link (Ctrl+V) and click Install.
fr.FinishedLabel=Smart Subtitle Sync est installé.%n%nDernière étape, une seule fois : clic droit sur son icône près de l'horloge › « Copier le lien de l'add-on ». Puis dans Stremio › Extensions › Ajouter une extension, colle le lien (Ctrl+V) et clique sur Installer.
es.FinishedLabel=Smart Subtitle Sync está instalado.%n%nÚltimo paso, solo una vez: clic derecho en su icono junto al reloj › «Copiar el enlace del add-on». Luego en Stremio › Add-ons › Añadir add-on, pega el enlace (Ctrl+V) y pulsa Instalar.
de.FinishedLabel=Smart Subtitle Sync ist installiert.%n%nLetzter Schritt, nur einmal: Rechtsklick auf das Symbol neben der Uhr › „Add-on-Link kopieren“. Dann in Stremio › Add-ons › Add-on hinzufügen den Link einfügen (Strg+V) und auf Installieren klicken.
it.FinishedLabel=Smart Subtitle Sync è installato.%n%nUltimo passo, una sola volta: clic destro sull'icona vicino all'orologio › «Copia il link dell'add-on». Poi in Stremio › Add-on › Aggiungi add-on, incolla il link (Ctrl+V) e clicca su Installa.
pt.FinishedLabel=O Smart Subtitle Sync está instalado.%n%nÚltimo passo, só uma vez: clique direito no ícone junto ao relógio › «Copiar o link do add-on». Depois, no Stremio › Add-ons › Adicionar add-on, cola o link (Ctrl+V) e clica em Instalar.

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
; After an update from the app (silent install), start it again.
Filename: "{app}\{#AppExe}"; Flags: nowait; Check: WizardSilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "StopApp"
