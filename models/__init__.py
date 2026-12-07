"""
Package models : Regroupe les 8 classes métier POO du projet.
"""

from models.constants import (
    ROLES_VALIDES,
    TYPES_SALLES,
    TYPES_SEANCES,
    JOURS_VALIDES,
    CRENEAUX_STANDARDS,
    STATUTS_RESERVATION,
)
from models.utilisateur import Utilisateur, Administrateur, Enseignant, Etudiant
from models.filiere import Filiere
from models.groupe import Groupe
from models.module import Module
from models.salle import Salle
from models.seance import Seance
from models.emploi_du_temps import EmploiDuTemps
from models.reservation import Reservation

__all__ = [
    "ROLES_VALIDES",
    "TYPES_SALLES",
    "TYPES_SEANCES",
    "JOURS_VALIDES",
    "CRENEAUX_STANDARDS",
    "STATUTS_RESERVATION",
    "Utilisateur",
    "Administrateur",
    "Enseignant",
    "Etudiant",
    "Filiere",
    "Groupe",
    "Module",
    "Salle",
    "Seance",
    "EmploiDuTemps",
    "Reservation",
]