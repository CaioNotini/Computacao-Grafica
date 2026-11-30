; Script do Inno Setup para o instalador Windows do TP1 - Computação Gráfica 2D.
; Compilar com o Inno Setup Compiler (ISCC.exe) apos gerar dist\TP1_CG2D.exe
; via PyInstaller (--onefile --windowed).

#define MyAppName "TP1 Computacao Grafica 2D"
#define MyAppVersion "1.0"
#define MyAppExeName "TP1_CG2D.exe"

[Setup]
AppId={{B8E2B6B1-9C1B-4B7A-9B7B-TP1CG2D000001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=TP1_CG2D_Setup
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na Área de Trabalho"; GroupDescription: "Atalhos adicionais:"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
; O build --onefile do PyInstaller já embute Python + Pygame estaticamente,
; então não há bibliotecas externas adicionais para distribuir separadamente.

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Executar {#MyAppName}"; Flags: nowait postinstall skipifsilent
