# -*- coding: utf-8 -*-
"""Réglages de l'interface et calendrier du contrat partagé avec le générateur."""
from services.generator import JOURS as JOURS_CONTRAT, CRENEAUX as CRENEAUX_CONTRAT

ETABLISSEMENT = {
    "sigle": "FSTT",
    "nom": "Faculté des Sciences et Techniques de Tanger",
    "slogan": "Gestion intelligente des emplois du temps",
    "logo": None,
}
ROLES = {"ADMIN": "admin", "ENSEIGNANT": "prof", "ETUDIANT": "etudiant"}
FENETRE = {"largeur": 1280, "hauteur": 780, "largeur_min": 1000, "hauteur_min": 650}
JOURS = list(JOURS_CONTRAT)
CRENEAUX = [tuple(creneau.split("-")) for creneau in CRENEAUX_CONTRAT]
TYPES_SEANCE = ["Cours", "CM", "TD", "TP", "Examen"]
STATUTS = {"EN_ATTENTE": "en_attente", "ACCEPTEE": "validee", "REFUSEE": "refusee"}
SEUIL_SURCHARGE = 0.8
