# Jarvis : mon assistant personnel

Des missions planifiées pour [OpenJarvis](https://github.com/open-jarvis/OpenJarvis). L'IA tourne sur ton ordinateur, gratuitement.

## Installer sous Windows

1. Télécharge ce dossier et extrais-le (clic droit, « Extraire tout »).
2. Double-clique sur `Installer-Jarvis.cmd`. Il faut Internet et environ 10 Go libres.
3. Sur le Bureau, ouvre « Parler a Jarvis ». Les missions démarrent seules à chaque allumage.

Le modèle est choisi selon la mémoire du PC. Tes fichiers sont dans « Dossier Jarvis », sur le Bureau. Pour arrêter les démarrages automatiques, supprime « Missions Jarvis » du dossier `shell:startup`.

### Parler à voix haute (Windows)

Double-clique ensuite sur `Installer-Vocal.cmd`, puis ouvre « Jarvis vocal » sur le Bureau. Il écoute, comprend et répond en français, sur ton PC. Ce mode n'a pas accès à Internet, à tes mails ni à ton agenda.

L'installation mesure ton PC pour choisir le modèle. Pour en changer, écris `qwen3.5:2b` (rapide) ou `qwen3.5:4b` (meilleur) dans `%LOCALAPPDATA%\Jarvis\modeles-voix\modele.txt`.

## Installer sous macOS, Linux ou WSL2

```bash
git clone https://github.com/maidemahamat3-oss/ai-video-saas.git
cd ai-video-saas/jarvis
./installer.sh
```

Pour utiliser ton profil, place `profil.md` dans ce dossier avant d'installer, ou modifie ensuite `~/Jarvis/profil.md`. Ne le publie pas : le dépôt est public.

## Utiliser (macOS, Linux, WSL2)

```bash
~/Jarvis/jarvis-missions demarrer       # suit le planning (laisse la fenêtre ouverte)
~/Jarvis/jarvis-missions lancer idees   # une mission tout de suite
~/Jarvis/jarvis-missions liste
```

| Mission | Quand | Résultat |
|---|---|---|
| `matin` | tous les jours, 7h50 | la priorité du jour |
| `marketing` | du lundi au vendredi, 8h25 | cible du jour, message et post pour trouver des clients |
| `idees` | lundi et jeudi, 9h10 | 5 idées de vidéos |
| `veille` | mardi et vendredi, 9h20 | tendances, avec les liens |
| `a-faire` | chaque heure, 9h35 à 20h35 | fait les lignes `- [ ] ...` de `a-faire.md` |
| `publication` | tous les jours, 18h10 | légendes et hashtags pour chaque texte de `textes/` |
| `bilan` | dimanche, 18h40 | bilan et plan de la semaine |

Les résultats sont dans `~/Jarvis/resultats/`. Note une ligne par jour dans `~/Jarvis/journal.md` : le plan et le bilan s'en servent.

Si l'ordinateur était éteint, la mission manquée est faite au démarrage suivant. Pour changer une heure ou une consigne, modifie le fichier dans `~/Jarvis/missions/` puis redémarre.

## À savoir

- Jarvis prépare, tu valides : ces missions ne peuvent ni publier, ni envoyer, ni lancer de commande. Leur seul outil est la recherche web.
- Sous macOS et Linux, `jarvis ask`, lui, a accès au terminal par défaut et n'attend pas ta confirmation. Pour l'éviter, retire `shell_exec` et `code_interpreter` de `~/.openjarvis/config.toml`.
- `jarvis scheduler start` ne fait que simuler les tâches. Utilise `jarvis-missions demarrer`.
- Sous macOS et Linux, le modèle de départ (`qwen3.5:2b`) est limité. Avec 16 Go de mémoire, essaie `ollama pull qwen3.5:9b`, puis `jarvis config set intelligence.default_model qwen3.5:9b`.
- La recherche web gratuite est limitée. Une clé gratuite You.com (`YOUDOTCOM_API_KEY`) la rend plus fiable.
