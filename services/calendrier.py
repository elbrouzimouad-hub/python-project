"""Lecture du calendrier local, avec les quatre périodes historiques par défaut."""
from models.constants import CRENEAUX_STANDARDS, creneau_valide


def lire_creneaux(gestion):
    if not (gestion.dossier_donnees / "creneaux.json").exists():
        return CRENEAUX_STANDARDS
    plages = tuple(ligne["id"] for ligne in gestion.charger("creneaux.json"))
    if not plages or not all(creneau_valide(p) for p in plages):
        raise ValueError("Le calendrier contient une période invalide.")
    if any(a.split("-")[1] > b.split("-")[0] for a, b in zip(plages, plages[1:])):
        raise ValueError("Les périodes doivent être ordonnées et distinctes.")
    return plages
