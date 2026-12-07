# -*- coding: utf-8 -*-
"""
statistiques.py : calculs de statistiques d'occupation (AUCUN widget : fonctions pures).
Une « occupation » = une salle utilisée à un jour et un créneau donnés (on ne compte qu'une fois
une même salle au même moment, même si deux séances s'y chevauchent).
"""
from config import JOURS, SEUIL_SURCHARGE
from gui.donnees import horaires
from gui.donnees import charger_json


def _occupations():
    """Ensemble des (salle_id, jour, heure_debut) occupés, limités aux créneaux définis."""
    debuts = {c[0] for c in horaires()}
    return {(s["salle_id"], s["jour"], s["creneau"].split("-")[0])
            for s in charger_json("emplois_du_temps.json")
            if s["jour"] in JOURS and s["creneau"].split("-")[0] in debuts}


def nb_creneaux_semaine():
    return len(JOURS) * len(horaires())


def occupation_par_salle():
    """Liste de dictionnaires {salle, nb, total, taux}, de la plus occupée à la moins occupée."""
    occupations = _occupations()
    total = nb_creneaux_semaine()
    resultat = []
    for salle in charger_json("salles.json"):
        nb = sum(1 for (sid, _, _) in occupations if sid == salle["id"])
        resultat.append({"salle": salle, "nb": nb, "total": total, "taux": nb / total})
    return sorted(resultat, key=lambda r: r["taux"], reverse=True)


def taux_global():
    """Pourcentage (0 à 1) de l'ensemble des créneaux-salles de la semaine occupés."""
    nb_salles = len(charger_json("salles.json"))
    return len(_occupations()) / (nb_salles * nb_creneaux_semaine()) if nb_salles else 0.0


def charge_par_creneau():
    """Dictionnaire {(jour, heure_debut): {"nb": salles occupées, "taux": nb / nb_salles}}."""
    occupations = _occupations()
    nb_salles = len(charger_json("salles.json"))
    charge = {}
    for jour in JOURS:
        for debut, _ in horaires():
            nb = sum(1 for (_, j, d) in occupations if j == jour and d == debut)
            charge[(jour, debut)] = {"nb": nb, "taux": nb / nb_salles if nb_salles else 0.0}
    return charge


def creneaux_surcharges(seuil=SEUIL_SURCHARGE):
    """Liste de (jour, heure_debut, nb, taux) des créneaux dont le taux atteint le seuil."""
    return [(j, d, c["nb"], c["taux"]) for (j, d), c in charge_par_creneau().items()
            if c["nb"] > 0 and c["taux"] >= seuil]