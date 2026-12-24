"""Lance les missions planifiées avec OpenJarvis.

`jarvis scheduler start` ne fait que simuler les tâches (il démarre sans modèle).
Ce lanceur utilise le même planificateur, mais relié au vrai système.

    python missions.py liste
    python missions.py lancer matin
    python missions.py demarrer
"""

from __future__ import annotations

import argparse
import os
import re
import socket
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from openjarvis.core.paths import get_config_dir
from openjarvis.operators.loader import load_operator
from openjarvis.scheduler.scheduler import ScheduledTask, TaskScheduler
from openjarvis.scheduler.store import SchedulerStore

DOSSIER = Path(os.environ.get("JARVIS_DOSSIER", Path.home() / "Jarvis")).expanduser()
MAX_CARACTERES = 6000  # par fichier : les petits modèles locaux ont peu de contexte
TACHE = re.compile(r"^(\s*[-*] )\[ \] (\S.*)$")


def charger_missions() -> dict:
    missions = {}
    for chemin in sorted((DOSSIER / "missions").glob("*.toml")):
        mission = load_operator(chemin)
        missions[mission.id] = mission
    if not missions:
        sys.exit(f"Aucune mission dans {DOSSIER / 'missions'}. Lance d'abord installer.sh.")
    return missions


def lire(chemin: Path) -> str:
    """Contenu du fichier ; la fin est gardée, car le journal s'allonge par le bas."""
    if not chemin.exists():
        return ""
    return chemin.read_text(encoding="utf-8").strip()[-MAX_CARACTERES:]


def fuseau_local() -> str:
    """Nom du fuseau, obligatoire : sans lui OpenJarvis lirait les horaires en UTC."""
    candidats = [os.environ.get("JARVIS_FUSEAU"), os.environ.get("TZ")]
    lien = os.path.realpath("/etc/localtime")
    if "zoneinfo/" in lien:
        candidats.append(lien.split("zoneinfo/", 1)[1])
    if Path("/etc/timezone").is_file():
        candidats.append(Path("/etc/timezone").read_text().strip())
    try:  # Windows, où l'installateur ajoute tzlocal
        from tzlocal import get_localzone_name

        candidats.append(get_localzone_name())
    except Exception:
        pass
    for nom in filter(None, candidats):
        try:
            return ZoneInfo(nom).key
        except (ZoneInfoNotFoundError, ValueError):
            continue
    sys.exit("Fuseau horaire inconnu. Exemple : JARVIS_FUSEAU=Europe/Paris")


class Lanceur:
    """Exécute une mission et range le résultat. Sert de `system` au planificateur."""

    def __init__(self, missions: dict, systeme=None) -> None:
        self.missions = missions
        self._systeme = systeme

    @property
    def systeme(self):
        if self._systeme is None:
            from openjarvis.system import SystemBuilder

            # Aucun outil par défaut : la config d'OpenJarvis active shell_exec, et
            # une mission sans surveillance n'a droit qu'aux outils de son fichier.
            self._systeme = SystemBuilder().tools([]).build()
        return self._systeme

    def ask(self, prompt: str, **_) -> str:
        """Appelé par le planificateur : le prompt est l'identifiant de la mission."""
        try:
            return self.lancer(prompt)
        except Exception as exc:
            print(f"[échec] {prompt} : {exc}", flush=True)
            raise

    def lancer(self, mission_id: str) -> str:
        mission = self.missions[mission_id]
        source = mission.settings.get("source")
        if source == "a-faire":
            faits = self._taches(mission)
        elif source == "textes":
            faits = self._textes(mission)
        else:
            faits = [self._executer(mission, "Réalise ta mission maintenant.")]
        message = "\n".join(str(f) for f in faits) or "Rien de nouveau à traiter."
        print(f"[ok] {mission.name} : {message}", flush=True)
        return message

    def _taches(self, mission) -> list[Path]:
        fichier = DOSSIER / "a-faire.md"
        lignes = fichier.read_text(encoding="utf-8").splitlines() if fichier.exists() else []
        faits = []
        for ligne in lignes:
            trouve = TACHE.match(ligne)
            if not trouve:
                continue
            sortie = self._executer(mission, f"Tâche : {trouve[2]}", trouve[2])
            # Relu ici : l'utilisateur a pu modifier la liste pendant l'exécution.
            actuelles = fichier.read_text(encoding="utf-8").splitlines()
            if ligne in actuelles:
                actuelles[actuelles.index(ligne)] = f"{trouve[1]}[x] {trouve[2]}"
                fichier.write_text("\n".join(actuelles) + "\n", encoding="utf-8")
            faits.append(sortie)
        return faits

    def _textes(self, mission) -> list[Path]:
        faits = []
        for texte in sorted((DOSSIER / "textes").glob("*")):
            if texte.suffix.lower() not in {".md", ".txt"} or not lire(texte):
                continue
            sortie = DOSSIER / "resultats" / mission.id / f"{texte.stem}.md"
            if sortie.exists() and sortie.stat().st_mtime >= texte.stat().st_mtime:
                continue
            demande = f"Texte « {texte.stem} » :\n\n{lire(texte)}"
            faits.append(self._executer(mission, demande, sortie=sortie))
        return faits

    def _executer(self, mission, demande: str, nom: str = "", sortie: Path | None = None) -> Path:
        maintenant = datetime.now()
        dossier = DOSSIER / "resultats" / mission.id
        blocs = [
            lire(get_config_dir() / "SOUL.md"),
            f"Date : {maintenant:%d/%m/%Y %H:%M}.",
            mission.system_prompt.strip(),
            f"# Profil de l'utilisateur\n{lire(DOSSIER / 'profil.md') or '(vide)'}",
        ]
        for fichier in mission.settings.get("fichiers", []):
            blocs.append(f"# Contenu de {fichier}\n{lire(DOSSIER / fichier) or '(vide)'}")
        combien = mission.settings.get("historique", 0)
        if combien:
            anciens = sorted(dossier.glob("*.md"))[-combien:]
            blocs.append(
                "# Résultats précédents\n" + ("\n\n".join(map(lire, anciens)) or "(aucun)")
            )

        reponse = self.systeme.ask(
            demande,
            context=False,
            agent="operative",
            tools=mission.tools or None,
            system_prompt="\n\n".join(blocs),
            temperature=mission.temperature,
            max_tokens=4096,
        )
        contenu = (reponse.get("content") or "").strip()
        if reponse.get("error") or (reponse.get("metadata") or {}).get("max_turns_exceeded"):
            raise RuntimeError(contenu or "mission interrompue")
        if not contenu:
            raise RuntimeError("le modèle n'a rien répondu")
        if mission.settings.get("web_obligatoire") and not any(
            r["tool_name"] == "web_search" and r["success"]
            for r in reponse.get("tool_results", [])
        ):
            contenu = "> ⚠️ Aucune recherche web n'a abouti : ne te fie pas à ce résultat.\n\n" + contenu

        if sortie is None:
            suffixe = re.sub(r"[^\w]+", "-", nom.lower()).strip("-")[:50]
            sortie = dossier / f"{maintenant:%Y-%m-%d-%H%M%S}{'-' + suffixe if suffixe else ''}.md"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        titre = nom or mission.name
        sortie.write_text(
            f"# {titre}\n\n_{maintenant:%d/%m/%Y à %H:%M}_\n\n{contenu}\n", encoding="utf-8"
        )
        return sortie


def synchroniser(planificateur: TaskScheduler, store: SchedulerStore, missions: dict) -> None:
    """Aligne les tâches enregistrées sur les fichiers de missions.

    Une tâche inchangée garde son échéance : si l'ordinateur était éteint à
    l'heure prévue, la mission est rattrapée au démarrage.
    """
    fuseau = fuseau_local()
    for tache in store.list_tasks():
        if tache["id"] not in missions:
            store.delete_task(tache["id"])
    for mission in missions.values():
        ancienne = store.get_task(mission.id)
        voulu = (mission.schedule_type, mission.schedule_value, fuseau)
        if ancienne and voulu == (
            ancienne["schedule_type"],
            ancienne["schedule_value"],
            ancienne["metadata"].get("timezone"),
        ):
            continue
        tache = ScheduledTask(
            id=mission.id,
            prompt=mission.id,
            schedule_type=mission.schedule_type,
            schedule_value=mission.schedule_value,
            agent="operative",
            metadata={"timezone": fuseau},
        )
        tache.next_run = planificateur._compute_next_run(tache)
        store.save_task(tache.to_dict())


def demarrer(missions: dict, intervalle: int) -> None:
    # Un port local sert de verrou : deux lanceurs feraient chaque mission en double.
    verrou = socket.socket()
    try:
        verrou.bind(("127.0.0.1", 47653))
        verrou.listen()
    except OSError:
        sys.exit("Les missions tournent déjà dans une autre fenêtre.")
    store = SchedulerStore(DOSSIER / "missions.db")
    planificateur = TaskScheduler(store, Lanceur(missions), poll_interval=intervalle)
    synchroniser(planificateur, store, missions)
    print("Jarvis est au travail. Laisse cette fenêtre ouverte (Ctrl+C pour arrêter).")
    for tache in sorted(store.list_tasks(), key=lambda t: t["next_run"]):
        quand = datetime.fromisoformat(tache["next_run"]).astimezone()
        print(f"  {quand:%d/%m %H:%M}  {missions[tache['id']].name}", flush=True)
    planificateur.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nJarvis s'arrête.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Missions de Jarvis")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("liste", help="voir les missions")
    actions.add_parser("lancer", help="lancer une mission tout de suite").add_argument("mission")
    actions.add_parser("demarrer", help="suivre le planning").add_argument(
        "--intervalle", type=int, default=30, help="secondes entre deux vérifications"
    )
    args = parser.parse_args()
    missions = charger_missions()

    if args.action == "liste":
        for mission in missions.values():
            print(f"{mission.id:12} {mission.schedule_value:16} {mission.name}")
    elif args.action == "lancer":
        if args.mission not in missions:
            sys.exit(f"Mission inconnue. Choix : {', '.join(missions)}")
        Lanceur(missions).lancer(args.mission)
    else:
        demarrer(missions, args.intervalle)


if __name__ == "__main__":
    main()
