# Ajoute la voix à Jarvis (après Installer-Jarvis.cmd). Sans droits administrateur.
# Lance-le en double-cliquant sur Installer-Vocal.cmd. Relançable sans risque.
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$env:PYTHONUTF8 = '1'

$Programme = Join-Path $env:LOCALAPPDATA 'Jarvis'
$Venv = Join-Path $Programme 'voix'   # séparé : les missions peuvent continuer pendant l'installation
$Python = Join-Path $Venv 'Scripts\python.exe'
$Dossier = Join-Path $env:USERPROFILE 'Jarvis'

function Etape($texte) { Write-Host "`n== $texte" -ForegroundColor Cyan }
function Verifier($quoi) { if ($LASTEXITCODE -ne 0) { throw "Échec : $quoi" } }
function Trouver($nom, $secours) {
    $commande = Get-Command $nom -ErrorAction SilentlyContinue
    if ($commande) { return $commande.Source }
    if (Test-Path $secours) { return $secours }
    throw "$nom est introuvable. Lance d'abord Installer-Jarvis.cmd."
}
$uv = Trouver 'uv' (Join-Path $env:USERPROFILE '.local\bin\uv.exe')
$ollama = Trouver 'ollama' (Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe')

Etape '1/4 Outils pour la voix'
if (-not (Test-Path $Python)) {
    & $uv venv --python 3.12 $Venv
    Verifier 'création de Python'
}
& $uv pip install --python $Python 'faster-whisper==1.2.1' 'av==18.1.1' 'ctranslate2==4.9.4' 'onnxruntime==1.32.0' 'piper-tts==1.9.2' 'sounddevice==0.5.6' numpy msvc-runtime
Verifier 'installation des outils'

Etape '2/4 Modèle rapide (environ 3 Go)'
$pret = $false
foreach ($essai in 1..30) {
    try {
        Invoke-WebRequest 'http://127.0.0.1:11434/api/version' -UseBasicParsing -TimeoutSec 3 | Out-Null
        $pret = $true
        break
    } catch {
        if ($essai -eq 2) { Start-Process $ollama -ArgumentList 'serve' -WindowStyle Hidden }
        Start-Sleep -Seconds 2
    }
}
if (-not $pret) { throw 'Ollama ne démarre pas. Redémarre le PC puis relance ce fichier.' }
& $ollama pull 'qwen3.5:2b'
Verifier 'téléchargement du modèle'

Etape '3/4 Voix française et test'
New-Item -ItemType Directory -Force -Path $Dossier | Out-Null
Copy-Item (Join-Path $PSScriptRoot 'voix.py') "$Dossier\voix.py" -Force
& $Python "$Dossier\voix.py" preparer
Verifier 'test de la voix'

Etape '4/4 Raccourci'
$shell = New-Object -ComObject WScript.Shell
$bureau = [Environment]::GetFolderPath('Desktop')
$r = $shell.CreateShortcut("$bureau\Jarvis vocal.lnk")
$r.TargetPath = $env:ComSpec
$r.Arguments = "/k `"set PYTHONUTF8=1&& `"$Python`" `"$Dossier\voix.py`"`""
$r.WorkingDirectory = $Dossier
$r.Save()

Write-Host "`nC'est prêt ! Sur le Bureau, ouvre « Jarvis vocal » et parle." -ForegroundColor Green
