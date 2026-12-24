#!/usr/bin/env bash
# Installe OpenJarvis (si besoin) et les missions. macOS, Linux ou WSL2.
# Relançable sans risque : tes fichiers personnels ne sont jamais écrasés.
set -euo pipefail

ICI="$(cd "$(dirname "$0")" && pwd)"
CONFIG="${OPENJARVIS_HOME:-$HOME/.openjarvis}"
DOSSIER="${JARVIS_DOSSIER:-$HOME/Jarvis}"
PYTHON="$CONFIG/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
    tmp="$(mktemp)"
    curl -fsSL https://open-jarvis.github.io/OpenJarvis/install.sh -o "$tmp"
    bash "$tmp" --no-analytics
    rm -f "$tmp"
fi

copier() { [[ -e "$2" ]] || cp "$1" "$2"; }

mkdir -p "$DOSSIER"/{missions,textes,resultats}
cp "$ICI/missions.py" "$DOSSIER/missions.py"
for f in "$ICI"/missions/*.toml; do copier "$f" "$DOSSIER/missions/$(basename "$f")"; done
if [[ -f "$ICI/profil.md" ]]; then
    copier "$ICI/profil.md" "$DOSSIER/profil.md"
else
    copier "$ICI/profil.exemple.md" "$DOSSIER/profil.md"
fi
[[ -e "$DOSSIER/journal.md" ]] || printf '# Journal\n\nUne ligne par jour : ce que tu as fait, tes chiffres, tes blocages.\n' > "$DOSSIER/journal.md"
[[ -e "$DOSSIER/a-faire.md" ]] || printf '# À faire par Jarvis\n\nUne tâche par ligne, sous la forme : - [ ] ma tâche\n' > "$DOSSIER/a-faire.md"

# OpenJarvis crée ces deux fichiers presque vides : on ne remplace que ce modèle.
est_modele() { [[ ! -e "$1" || "$(cat "$1")" == "$2" ]]; }
if est_modele "$CONFIG/SOUL.md" $'# Agent Persona\n\nYou are Jarvis, a helpful personal AI assistant.'; then
    cp "$ICI/SOUL.md" "$CONFIG/SOUL.md"
fi
if est_modele "$CONFIG/USER.md" '# User Profile'; then
    ln -sf "$DOSSIER/profil.md" "$CONFIG/USER.md"   # utilisé aussi par `jarvis chat`
fi

cat > "$DOSSIER/jarvis-missions" <<EOF
#!/usr/bin/env bash
JARVIS_DOSSIER="$DOSSIER" exec "$PYTHON" "$DOSSIER/missions.py" "\$@"
EOF
chmod +x "$DOSSIER/jarvis-missions"

echo
echo "C'est prêt. Dossier : $DOSSIER"
echo "  Tester   : $DOSSIER/jarvis-missions lancer matin"
echo "  Démarrer : $DOSSIER/jarvis-missions demarrer"
echo "  Discuter : jarvis"
