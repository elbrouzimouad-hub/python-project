"""
Constantes communes du projet (conformes au Contrat d'Intégration Technique).
"""

ROLES_VALIDES = ("admin", "prof", "etudiant")

TYPES_SALLES = ("cours", "tp", "amphi")

TYPES_SEANCES = ("Cours", "CM", "TD", "TP", "Examen")

JOURS_VALIDES = (
    "Lundi",
    "Mardi",
    "Mercredi",
    "Jeudi",
    "Vendredi",
    "Samedi",
)

CRENEAUX_STANDARDS = (
    "09:00-10:30",
    "10:45-12:15",
    "14:15-15:45",
    "16:00-17:30",
)

STATUTS_RESERVATION = ("en_attente", "validee", "refusee")

def creneau_valide(creneau):
    from datetime import datetime
    if not isinstance(creneau, str):
        return False
    try:
        debut, fin = creneau.split("-")
        heures = [datetime.strptime(h, "%H:%M").strftime("%H:%M") for h in (debut, fin)]
        return heures == [debut, fin] and debut < fin
    except ValueError:
        return False


