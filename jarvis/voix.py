"""Parler à Jarvis à voix haute, en français. Tout reste sur l'ordinateur.

    python voix.py preparer   # télécharge l'écoute et la voix (une seule fois)
    python voix.py            # discuter

Pour aller vite, chaque phrase est lue dès qu'elle est écrite, sans attendre la
fin de la réponse, et les modèles restent chargés pendant la discussion.
"""

from __future__ import annotations

import json
import os
import queue
import re
import sys
import threading
import time
import unicodedata
import urllib.request
from collections import deque
from datetime import datetime
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
if sys.platform == "win32":  # bibliothèques Microsoft fournies par msvc-runtime
    os.add_dll_directory(str(Path(sys.prefix) / "Scripts"))

import numpy as np

DOSSIER = Path(os.environ.get("JARVIS_DOSSIER", Path.home() / "Jarvis")).expanduser()
MODELES = Path(os.environ.get("JARVIS_VOIX", Path(sys.prefix).parent / "modeles-voix"))
OLLAMA = "http://127.0.0.1:11434"


def choix(nom: str, defaut: str) -> str:
    """Réglage mesuré par « preparer » sur cet ordinateur."""
    fichier = MODELES / f"{nom}.txt"
    return fichier.read_text(encoding="utf-8-sig").strip() if fichier.exists() else defaut


MODELE = choix("modele", "qwen3.5:2b")
ECOUTE = choix("ecoute", "base")
VITESSE_MIN = 9  # mots par seconde pour que le modèle 4b reste agréable à écouter
ECOUTE_MAX = 1.6  # secondes pour comprendre une phrase avec « small », plus précis que « base »
AMORCE = "Bonjour Jarvis. Quelle heure est-il ? Donne-moi une idée pour mon client."
VOIX = "fr_FR-tom-medium"
URL_VOIX = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/tom/medium/{VOIX}"

FREQUENCE = 16000
BLOC = 480  # 30 ms
SILENCE = 0.8  # secondes de silence qui terminent une question
PAROLE_MIN = 0.25  # en dessous, c'est un bruit
QUESTION_MAX = 30
VEILLE = 90  # sans parole pendant ce temps, le micro est coupé
MESSAGES_GARDES = 12

CONSIGNE = """Tu es Jarvis, l'assistant vocal de l'utilisateur. Ta réponse est lue à voix haute.
- Réponds en français, en le tutoyant, en une à trois phrases courtes. La première est très courte et donne l'essentiel.
- Pas de liste, de titre, d'emoji ni de mise en forme : écris comme on parle.
- Sa question vient d'une reconnaissance vocale : devine les mots mal compris.
- S'il demande un message ou une idée, donne-le directement, prêt à utiliser.
- N'invente jamais un fait, un chiffre ou un nom. Si tu ne sais pas, dis-le.
- Ici, tu n'as accès ni à Internet, ni à ses mails, ni à son agenda, et tu ne peux rien envoyer."""

ACCUEIL = "Bonjour, je t'écoute."
# Un petit modèle suit mieux des exemples que des règles.
EXEMPLES = [
    ("Est-ce que j'ai des mails importants ?", "Je ne peux pas le savoir : ici, je n'ai pas accès à tes mails. Demande plutôt à Claude."),
    ("J'ai quoi dans mon agenda ?", "Je ne vois pas ton agenda d'ici. Demande plutôt à Claude."),
    ("Tu peux envoyer un message à mon client ?", "Non, je ne peux rien envoyer. Mais je peux te préparer le texte, et tu l'enverras."),
    ("Tu travailles pour qui ?", "Pour toi. Je t'aide sur tes projets et tes clients, pour que tu gagnes du temps."),
    ("Bonjour", ACCUEIL),
]
DEBUT_LISIBLE = re.compile(r"^.{25,}?[,;]\s+", re.S)
FIN_DE_PHRASE = re.compile(r"[.!?…:]+[\"»)]*\s+|\n+")
AU_REVOIR = {"au revoir", "au revoir jarvis", "stop", "stop jarvis", "arrete toi", "a plus jarvis"}


def simplifier(texte: str) -> str:
    sans_accent = unicodedata.normalize("NFD", texte.lower())
    sans_accent = "".join(c for c in sans_accent if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", sans_accent))


def a_lire(texte: str) -> str:
    """Retire ce qu'une voix lirait mal : mise en forme, liens, emojis."""
    texte = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", texte)
    texte = re.sub(r"https?://\S+", "", texte)
    texte = re.sub(r"^\s*(?:[-*•#>]+|\d+[.)])\s+", "", texte)
    texte = re.sub(r"[*_`#]", "", texte)
    texte = "".join(c for c in texte if unicodedata.category(c) not in {"So", "Sk", "Cs"} and c != "\ufe0f")
    return " ".join(texte.split())


def tutoyer(profil: str) -> str:
    """« mes clients » devient « tes clients » : sinon le modèle parle de lui-même."""
    pour_toi = {"je": "tu", "j'": "tu ", "j’": "tu ", "moi": "toi", "mon": "ton", "ma": "ta", "mes": "tes"}

    def changer(mot: re.Match) -> str:
        nouveau = pour_toi[mot[0].lower()]
        return nouveau.capitalize() if mot[0][0].isupper() else nouveau

    return re.sub(r"\b(?:j['’]|(?:je|moi|mon|ma|mes)\b)", changer, profil, flags=re.I)


def reponse_directe(question: str) -> str | None:
    """L'heure et la date : l'horloge répond mieux et plus vite que le modèle."""
    demande, maintenant = simplifier(question), datetime.now()
    if re.search(r"\bquelle heure (?:est il|il est)\b|\bil est quelle heure\b", demande):
        return f"Il est {maintenant.hour} heures {maintenant.minute or ''}".strip() + "."
    if re.search(r"\bquel jour (?:on est|sommes nous|est on)\b|\bon est quel jour\b", demande):
        jours = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
        mois = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
        return f"On est {jours[maintenant.weekday()]} {maintenant.day} {mois[maintenant.month - 1]}."
    return None


def phrases(morceaux):
    """Découpe un texte reçu petit à petit, pour lire chaque phrase aussitôt."""
    attente, commence = "", False
    for morceau in morceaux:
        attente += morceau
        debut = 0
        # Tout au début, une virgule suffit : la voix démarre plus tôt.
        if not commence and not FIN_DE_PHRASE.search(attente) and (coupe := DEBUT_LISIBLE.match(attente)):
            yield coupe[0]
            attente, commence = attente[coupe.end() :], True
        while trouve := FIN_DE_PHRASE.search(attente, debut):
            phrase = attente[: trouve.end()]
            # « 1. » ou « M. » : trop court pour être une phrase.
            if "\n" not in trouve[0] and len(phrase.strip()) < 6:
                debut = trouve.end()
                continue
            yield phrase
            attente, debut, commence = attente[trouve.end() :], 0, True
    if attente.strip():
        yield attente


def capter(blocs) -> np.ndarray | None:
    """Renvoie la prochaine question, ou None si personne ne parle."""
    duree = BLOC / FREQUENCE
    avant = deque(maxlen=10)  # 0,3 s gardées pour ne pas couper le premier mot
    bruits = deque(maxlen=100)
    question, parole, silence, attente = [], 0.0, 0.0, 0.0
    for bloc in blocs:
        volume = float(np.sqrt(np.mean(np.square(bloc))))
        # Le seuil suit le bruit de la pièce (ventilateur, rue).
        seuil = max(0.006, 3 * float(np.percentile(bruits, 20))) if bruits else 0.012
        seuil = min(seuil, 0.05)
        parle = volume > seuil
        if not question:
            bruits.append(volume)
            avant.append(bloc)
            attente += duree
            if parle:
                question, parole, silence = list(avant), duree, 0.0
            elif attente >= VEILLE:
                return None
            continue
        question.append(bloc)
        if parle:
            parole, silence = parole + duree, 0.0
        else:
            silence += duree
        if silence >= SILENCE or len(question) * duree >= QUESTION_MAX:
            if parole >= PAROLE_MIN:
                return np.concatenate(question)
            question = []
            avant.clear()
    return None


class Oreille:
    def __init__(self, taille: str = ECOUTE) -> None:
        from faster_whisper import WhisperModel

        fils = max(2, min(8, (os.cpu_count() or 4) // 2))
        self.modele = WhisperModel(
            taille, device="cpu", compute_type="int8", cpu_threads=fils, download_root=str(MODELES)
        )
        self.comprendre(np.zeros(FREQUENCE, dtype="float32"), filtre=False)

    def comprendre(self, audio: np.ndarray, filtre: bool = True) -> str:
        segments, _ = self.modele.transcribe(
            audio,
            language="fr",
            beam_size=1,
            initial_prompt=AMORCE,
            vad_filter=filtre,  # sans lui, Whisper invente des mots sur du bruit
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        return "".join(s.text for s in segments if s.no_speech_prob < 0.8).strip()


class Bouche:
    """Prépare la phrase suivante pendant que la précédente est lue."""

    def __init__(self, jouer=None) -> None:
        from piper_tts import PiperVoice

        self.voix = PiperVoice.load(str(MODELES / f"{VOIX}.onnx"))
        self.jouer = jouer or self._haut_parleur
        self.synthese("Bonjour.")

    def synthese(self, texte: str) -> tuple[np.ndarray, int]:
        morceaux = list(self.voix.synthesize(texte))
        if not morceaux:
            return np.zeros(0, dtype="float32"), 22050
        return np.concatenate([m.audio_float_array for m in morceaux]), morceaux[0].sample_rate

    @staticmethod
    def _haut_parleur(audio: np.ndarray, frequence: int) -> None:
        import sounddevice as sd

        sd.play(audio, frequence)
        sd.wait()

    def couper(self) -> None:
        if self.jouer == self._haut_parleur:
            import sounddevice as sd

            sd.stop()

    def lire(self, textes) -> None:
        file: queue.Queue = queue.Queue()
        arret, erreurs = threading.Event(), []

        def lecture() -> None:
            while (son := file.get()) is not None:
                if arret.is_set():
                    continue
                try:
                    self.jouer(*son)
                except Exception as exc:
                    erreurs.append(exc)
                    arret.set()

        fil = threading.Thread(target=lecture, daemon=True)
        fil.start()
        try:
            for texte in textes:
                propre = a_lire(texte)
                if re.search(r"\w", propre):
                    audio, frequence = self.synthese(propre)
                    if len(audio):
                        file.put((audio, frequence))
            file.put(None)
            while fil.is_alive():  # join() sans délai bloquerait Ctrl+C sous Windows
                fil.join(0.1)
        except BaseException:
            arret.set()  # Ctrl+C : les phrases en attente ne sont pas lues
            self.couper()
            file.put(None)
            raise
        if erreurs:
            print(f"\n(Le son ne sort pas : {erreurs[0]})")


class Cerveau:
    def __init__(self) -> None:
        profil = DOSSIER / "profil.md"
        texte = profil.read_text(encoding="utf-8-sig").strip()[:3000] if profil.exists() else "(vide)"
        self.consigne = f"{CONSIGNE}\n\nCe que tu sais de l'utilisateur :\n{tutoyer(texte)}"
        # Ce début ne change jamais : Ollama le garde en mémoire après chauffer(),
        # et ne relit ensuite que la nouvelle question.
        self.accueil = [
            {"role": role, "content": texte}
            for echange in EXEMPLES
            for role, texte in zip(("user", "assistant"), echange)
        ]
        self.messages: list[dict] = []

    def _demander(self, messages: list[dict], longueur: int):
        corps = {
            "model": MODELE,
            "messages": [{"role": "system", "content": self.consigne}, *messages],
            "think": False,
            "stream": True,
            "keep_alive": "30m",
            "options": {"num_ctx": 4096, "num_predict": longueur, "temperature": 0.5},
        }
        requete = urllib.request.Request(
            f"{OLLAMA}/api/chat", json.dumps(corps).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(requete, timeout=180) as reponse:
            for ligne in reponse:
                donnees = json.loads(ligne)
                if donnees.get("error"):
                    raise RuntimeError(donnees["error"])
                yield donnees.get("message", {}).get("content", "")

    def chauffer(self) -> None:
        for _ in self._demander(self.accueil[:-1], 1):
            pass

    def repondre(self, question: str):
        if directe := reponse_directe(question):
            yield directe
            return
        demande = {"role": "user", "content": question}
        # Par blocs, pour ne pas changer le début de la discussion à chaque tour.
        if len(self.messages) >= MESSAGES_GARDES:
            self.messages = self.messages[-MESSAGES_GARDES // 2 :]
        texte = ""
        for morceau in self._demander([*self.accueil, *self.messages, demande], 300):
            texte += morceau
            yield morceau
        if texte.strip():
            self.messages += [demande, {"role": "assistant", "content": texte.strip()}]


def blocs_du_micro():
    """Le micro n'est ouvert que pendant l'écoute : Jarvis ne s'entend pas parler."""
    import sounddevice as sd

    with sd.InputStream(samplerate=FREQUENCE, channels=1, dtype="float32", blocksize=BLOC) as micro:
        while True:
            yield micro.read(BLOC)[0][:, 0].copy()


def ecouter() -> np.ndarray | None:
    blocs = blocs_du_micro()
    try:
        return capter(blocs)
    finally:
        blocs.close()


def repondre(question: str, cerveau: Cerveau, bouche: Bouche) -> float | None:
    """Affiche et lit la réponse. Renvoie le délai avant la première phrase."""
    depart, premiere = time.perf_counter(), []

    def affichees():
        for phrase in phrases(cerveau.repondre(question)):
            premiere or premiere.append(time.perf_counter() - depart)
            print(phrase, end="", flush=True)
            yield phrase

    print("Jarvis : ", end="", flush=True)
    bouche.lire(affichees())
    print()
    return premiere[0] if premiere else None


def discuter() -> None:
    print("Je me prépare, une minute au plus...", flush=True)
    cerveau = Cerveau()
    chauffe = threading.Thread(target=lambda: _sans_erreur(cerveau.chauffer), daemon=True)
    chauffe.start()
    oreille, bouche = Oreille(), Bouche()
    while chauffe.is_alive():
        chauffe.join(0.1)
    print("\nParle normalement, je réponds quand tu te tais.")
    print("Dis « au revoir » pour finir. Ctrl+C coupe ma réponse, ou ferme si je t'écoute.\n")
    bouche.lire([ACCUEIL])
    while True:
        print("(j'écoute...)", flush=True)
        audio = ecouter()
        if audio is None:
            input("Micro coupé. Appuie sur Entrée pour me parler. ")
            continue
        question = oreille.comprendre(audio)
        if not re.search(r"\w", question):
            continue
        print(f"Toi : {question}", flush=True)
        if simplifier(question) in AU_REVOIR:
            bouche.lire(["À bientôt !"])
            return
        try:
            repondre(question, cerveau, bouche)
        except KeyboardInterrupt:
            print("\n(réponse coupée)")
        except (OSError, RuntimeError) as exc:
            print(f"\nOllama ne répond pas ({exc}). Ouvre Ollama depuis le menu Démarrer, puis réessaie.")


def _sans_erreur(action) -> None:
    try:
        action()
    except Exception:
        pass  # la première question affichera le problème


def choisir_modele() -> None:
    """Le modèle 4b répond mieux : il est pris s'il est déjà là et assez rapide."""
    modele = "qwen3.5:2b"
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=10) as reponse:
            installes = {m["name"] for m in json.load(reponse)["models"]}
        if "qwen3.5:4b" in installes:
            corps = {
                "model": "qwen3.5:4b",
                "prompt": "Raconte une courte histoire.",
                "think": False,
                "stream": False,
                "options": {"num_predict": 40, "num_ctx": 4096},
            }
            requete = urllib.request.Request(
                f"{OLLAMA}/api/generate", json.dumps(corps).encode(), {"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(requete, timeout=120) as reponse:
                mesure = json.load(reponse)
            vitesse = mesure["eval_count"] / (mesure["eval_duration"] / 1e9)
            print(f"Vitesse du modèle 4b : {vitesse:.0f} mots par seconde.")
            if vitesse >= VITESSE_MIN:
                modele = "qwen3.5:4b"
    except (OSError, KeyError, ZeroDivisionError) as exc:
        print(f"Mesure impossible ({exc}).")
    (MODELES / "modele.txt").write_text(modele, encoding="utf-8")
    print(f"Modèle choisi pour la voix : {modele}")


def preparer() -> None:
    MODELES.mkdir(parents=True, exist_ok=True)
    for extension in ("onnx.json", "onnx"):
        cible = MODELES / f"{VOIX}.{extension}"
        if not cible.exists():
            partiel = cible.with_suffix(".partiel")
            urllib.request.urlretrieve(f"{URL_VOIX}.{extension}", partiel)
            partiel.replace(cible)
    # Vérifie toute la chaîne : la voix parle, l'oreille doit la comprendre.
    audio, frequence = Bouche(jouer=lambda *_: None).synthese("Bonjour, je suis prêt à travailler.")
    longueur = int(len(audio) * FREQUENCE / frequence)
    audio = np.interp(np.linspace(0, len(audio) - 1, longueur), np.arange(len(audio)), audio)
    audio = audio.astype("float32")
    for taille in ("small", "base"):
        oreille = Oreille(taille)
        depart = time.perf_counter()
        compris = oreille.comprendre(audio)
        duree = time.perf_counter() - depart
        print(f"Écoute « {taille} » : {duree:.1f} s")
        if duree <= ECOUTE_MAX:
            break
    if "bonjour" not in simplifier(compris):
        sys.exit(f"La reconnaissance vocale ne marche pas (compris : {compris!r}).")
    (MODELES / "ecoute.txt").write_text(taille, encoding="utf-8")
    for sens, nom in (("input", "micro"), ("output", "haut-parleur")):
        try:
            import sounddevice as sd

            print(f"{nom} : {sd.query_devices(kind=sens)['name']}")
        except Exception:
            print(f"Attention : aucun {nom} trouvé.")
    choisir_modele()
    print("Voix prête.")


def main() -> None:
    try:
        preparer() if sys.argv[1:] == ["preparer"] else discuter()
    except KeyboardInterrupt:
        print("\nÀ bientôt.")
    except Exception as exc:
        if "PortAudio" not in type(exc).__name__:
            raise
        sys.exit(
            f"Le micro ne répond pas ({exc}).\nWindows : Paramètres > Confidentialité et sécurité > "
            "Microphone, puis autorise les applications de bureau."
        )


if __name__ == "__main__":
    main()
