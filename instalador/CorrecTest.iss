#define MyAppName "CorrecTest"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Rubén Olveira-Araujo"
#define MyAppExeName "CorrecTest.exe"

[Setup]
AppId={{B6F3C2A1-7D4E-4C8B-9F2A-3E5D6C7B8A90}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL=https://github.com/rubolver/CorrecTest
AppSupportURL=https://github.com/rubolver/CorrecTest/issues
AppUpdatesURL=https://github.com/rubolver/CorrecTest/releases
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=CorrecTest_Instalador
SetupIconFile=..\correctest\recursos\CorrecTest.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
VersionInfoVersion=1.0.0.0
VersionInfoProductName=CorrecTest
VersionInfoDescription=Instalador de CorrecTest
VersionInfoCompany={#MyAppPublisher}
VersionInfoCopyright=© 2026 Rubén Olveira-Araujo. Licencia MIT

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "..\build_pyinstaller\onedir_dist\CorrecTest\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENCIA.txt"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Iniciar CorrecTest"; Flags: nowait postinstall skipifsilent
