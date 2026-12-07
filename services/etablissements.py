"""Annuaire des établissements et création atomique de leur espace JSON."""
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import hashlib
import hmac
import re
import secrets

from filelock import FileLock
from services.json_manager import JSONManager

RACINE = Path(__file__).resolve().parents[1] / "data"
FST = {"id": "fstt", "nom": "Faculté des Sciences et Techniques de Tanger", "sigle": "FSTT"}
FICHIERS = ("utilisateurs", "filieres", "groupes", "modules", "salles", "affectations",
            "emplois_du_temps", "reservations")


def hacher(mot):
    sel = secrets.token_bytes(16)
    empreinte = hashlib.pbkdf2_hmac("sha256", mot.encode(), sel, 600_000)
    return f"pbkdf2_sha256${sel.hex()}${empreinte.hex()}"


def mot_correct(mot, valeur):
    if not valeur.startswith("pbkdf2_sha256$"):
        return hmac.compare_digest(mot.encode(), valeur.encode())  # comptes historiques
    try:
        _, sel, empreinte = valeur.split("$")
        candidat = hashlib.pbkdf2_hmac("sha256", mot.encode(), bytes.fromhex(sel), 600_000)
        return hmac.compare_digest(candidat, bytes.fromhex(empreinte))
    except ValueError:
        return False


@dataclass
class Espace:
    identifiant: str
    nom: str
    sigle: str
    gestion: JSONManager
    verrou: FileLock


class Annuaire:
    def __init__(self, racine=RACINE):
        self.racine = Path(racine)
        self.campus = self.racine / "etablissements"
        self.campus.mkdir(parents=True, exist_ok=True)
        self.verrou = FileLock(str(self.campus / ".annuaire.lock"))

    def liste(self):
        resultat = [FST.copy()]
        for dossier in sorted(self.campus.glob("etab-*")):
            fiche, = JSONManager(dossier).charger("etablissement.json")
            resultat.append(fiche)
        return resultat

    def ouvrir(self, identifiant):
        fiche = next((f for f in self.liste() if f["id"] == identifiant), None)
        if fiche is None:
            raise ValueError("Établissement inconnu.")
        dossier = self.racine if identifiant == "fstt" else self.campus / identifiant
        return Espace(identifiant, fiche["nom"], fiche["sigle"], JSONManager(dossier),
                      FileLock(str(dossier / ".interface.lock")))

    def inscrire(self, nom, responsable, email, mot):
        nom = " ".join(nom.split())
        responsable = responsable.strip()
        email = email.strip().casefold()
        if not 2 <= len(nom) <= 140 or not 2 <= len(responsable) <= 120:
            raise ValueError("Renseignez le nom de l’établissement et celui du responsable.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Adresse e-mail invalide.")
        if not 8 <= len(mot) <= 128:
            raise ValueError("Choisissez un mot de passe de 8 à 128 caractères.")
        admin = {"id": "USR001", "nom": responsable, "email": email,
                 "password": hacher(mot), "role": "admin"}
        with self.verrou:
            if any(nom.casefold() in (f["nom"].casefold(), f["sigle"].casefold()) for f in self.liste()):
                raise ValueError("Cet établissement est déjà inscrit.")
            identifiant = "etab-" + uuid4().hex
            fiche = {"id": identifiant, "nom": nom, "sigle": nom}
            with TemporaryDirectory(dir=self.campus) as temporaire:
                dossier = Path(temporaire) / "nouveau"
                gestion = JSONManager(dossier)
                for fichier in FICHIERS:
                    lignes = [admin] if fichier == "utilisateurs" else []
                    if not gestion.sauvegarder(fichier + ".json", lignes):
                        raise OSError("Création des données impossible.")
                if not gestion.sauvegarder("etablissement.json", [fiche]):
                    raise OSError("Création de la fiche impossible.")
                dossier.rename(self.campus / identifiant)
        return identifiant
