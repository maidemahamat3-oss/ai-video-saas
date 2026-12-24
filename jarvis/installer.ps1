# Installe Jarvis sous Windows 10/11, sans droits administrateur.
# Lance-le en double-cliquant sur Installer-Jarvis.cmd.
# Relançable sans risque : tes fichiers personnels ne sont jamais écrasés.
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$env:PYTHONUTF8 = '1'

# Version d'OpenJarvis avec laquelle les missions ont été testées.
$Version = '6b53aac159c1c9f011bec070a9d26fbb5bc7a9ce'
$Ici = $PSScriptRoot
$Programme = Join-Path $env:LOCALAPPDATA 'Jarvis'
$Venv = Join-Path $Programme 'venv'
$Python = Join-Path $Venv 'Scripts\python.exe'
$Jarvis = Join-Path $Venv 'Scripts\jarvis.exe'
$Config = Join-Path $env:USERPROFILE '.openjarvis'
$Dossier = Join-Path $env:USERPROFILE 'Jarvis'

function Etape($texte) { Write-Host "`n== $texte" -ForegroundColor Cyan }
function Verifier($quoi) { if ($LASTEXITCODE -ne 0) { throw "Échec : $quoi" } }
function Copier($source, $cible) { if (-not (Test-Path $cible)) { Copy-Item $source $cible } }
function Ecrire($chemin, $texte) {
    # Sans BOM : Set-Content -Encoding UTF8 en ajoute un sous Windows PowerShell.
    [IO.File]::WriteAllText($chemin, $texte, (New-Object Text.UTF8Encoding $false))
}
function Trouver($nom, $secours) {
    $commande = Get-Command $nom -ErrorAction SilentlyContinue
    if ($commande) { return $commande.Source }
    if (Test-Path $secours) { return $secours }
    return $null
}

foreach ($d in $Programme, $Config, $Dossier, "$Dossier\missions", "$Dossier\textes", "$Dossier\resultats") {
    New-Item -ItemType Directory -Force -Path $d | Out-Null
}

Etape '1/5 Python'
$uvSecours = Join-Path $env:USERPROFILE '.local\bin\uv.exe'
$uv = Trouver 'uv' $uvSecours
if (-not $uv) {
    $script = Join-Path $env:TEMP 'uv-install.ps1'
    Invoke-WebRequest 'https://astral.sh/uv/install.ps1' -OutFile $script -UseBasicParsing
    & powershell -NoProfile -ExecutionPolicy Bypass -File $script
    Verifier 'installation de uv'
    $uv = Trouver 'uv' $uvSecours
    if (-not $uv) { throw 'uv est introuvable après son installation.' }
}
if (-not (Test-Path $Python)) {
    & $uv venv --python 3.12 $Venv
    Verifier 'création de Python'
}

Etape '2/5 OpenJarvis (quelques minutes)'
& $uv pip install --python $Python "openjarvis @ https://github.com/open-jarvis/OpenJarvis/archive/$Version.zip" tzlocal tzdata
Verifier "installation d'OpenJarvis"

Etape '3/5 Moteur IA (Ollama)'
$ollamaSecours = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
$ollama = Trouver 'ollama' $ollamaSecours
if (-not $ollama) {
    $setup = Join-Path $env:TEMP 'OllamaSetup.exe'
    $ProgressPreference = 'SilentlyContinue'   # sinon le téléchargement est très lent
    Invoke-WebRequest 'https://ollama.com/download/OllamaSetup.exe' -OutFile $setup -UseBasicParsing
    # Pas de -Wait : il attendrait aussi la fermeture d'Ollama, que l'installateur ouvre.
    $installation = Start-Process $setup -ArgumentList '/VERYSILENT', '/NORESTART' -PassThru
    $installation.WaitForExit()
    $ollama = Trouver 'ollama' $ollamaSecours
    if (-not $ollama) { throw "Ollama n'a pas pu être installé." }
}
$pret = $false
foreach ($essai in 1..30) {
    try {
        Invoke-WebRequest 'http://127.0.0.1:11434/api/version' -UseBasicParsing -TimeoutSec 3 | Out-Null
        $pret = $true
        break
    } catch {
        if ($essai -eq 5) { Start-Process $ollama -ArgumentList 'serve' -WindowStyle Hidden }
        Start-Sleep -Seconds 2
    }
}
if (-not $pret) { throw 'Ollama ne démarre pas. Redémarre le PC puis relance ce fichier.' }

Etape '4/5 Modèle IA (gros téléchargement)'
$memoire = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
$modele = if ($memoire -ge 12) { 'qwen3.5:4b' } else { 'qwen3.5:2b' }
Write-Host "Mémoire : $memoire Go, modèle choisi : $modele"
& $ollama pull $modele
Verifier 'téléchargement du modèle'

Etape '5/5 Missions'
# Sans shell_exec : Jarvis ne peut pas lancer de commande sur l'ordinateur.
if (-not (Test-Path "$Config\config.toml")) {
    Ecrire "$Config\config.toml" @"
[engine]
default = "ollama"

[intelligence]
default_model = "$modele"

[agent]
default_agent = "orchestrator"
context_from_memory = false

[tools]
enabled = ["web_search"]

[analytics]
enabled = false
"@
}
Copy-Item "$Ici\missions.py" "$Dossier\missions.py" -Force
Get-ChildItem "$Ici\missions\*.toml" | ForEach-Object { Copier $_.FullName "$Dossier\missions\$($_.Name)" }
$profil = if (Test-Path "$Ici\profil.md") { "$Ici\profil.md" } else { "$Ici\profil.exemple.md" }
Copier $profil "$Dossier\profil.md"
Copier "$Ici\SOUL.md" "$Config\SOUL.md"
Copier "$Dossier\profil.md" "$Config\USER.md"
if (-not (Test-Path "$Dossier\journal.md")) {
    Ecrire "$Dossier\journal.md" "# Journal`n`nUne ligne par jour : ce que tu as fait, tes chiffres, tes blocages.`n"
}
if (-not (Test-Path "$Dossier\a-faire.md")) {
    Ecrire "$Dossier\a-faire.md" "# À faire par Jarvis`n`nUne tâche par ligne, sous la forme : - [ ] ma tâche`n"
}

# --- raccourcis ---
$shell = New-Object -ComObject WScript.Shell
function Raccourci($chemin, $cible, $arguments, $fenetre) {
    $r = $shell.CreateShortcut($chemin)
    $r.TargetPath = $cible
    $r.Arguments = $arguments
    $r.WorkingDirectory = $Dossier
    $r.WindowStyle = $fenetre
    $r.Save()
}
$bureau = [Environment]::GetFolderPath('Desktop')
$demarrage = [Environment]::GetFolderPath('Startup')
$missions = "/k `"set PYTHONUTF8=1&& `"$Python`" `"$Dossier\missions.py`" demarrer`""
Raccourci "$bureau\Parler a Jarvis.lnk" $env:ComSpec "/k `"set PYTHONUTF8=1&& `"$Jarvis`" chat`"" 1
Raccourci "$bureau\Dossier Jarvis.lnk" $Dossier '' 1
Raccourci "$demarrage\Missions Jarvis.lnk" $env:ComSpec $missions 7
Start-Process "$demarrage\Missions Jarvis.lnk"

Write-Host "`nC'est prêt ! Sur le Bureau : « Parler a Jarvis » et « Dossier Jarvis »." -ForegroundColor Green
Write-Host 'Les missions démarrent toutes seules à chaque allumage du PC.'
