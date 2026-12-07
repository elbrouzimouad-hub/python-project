# -*- coding: utf-8 -*-
"""
generateur_factice.py : ancien exemple autonome du membre 2, conservé avec ses données de démonstration.
Il renvoie un rapport au format convenu :
    {"emploi_du_temps": [séances], "conflits": [...], "non_planifiees": [...]}
Il n'écrit JAMAIS dans les fichiers JSON : c'est l'interface qui enregistre, si l'admin le demande.
"""
import time

from config import JOURS
from gui.donnees import horaires
from gui.mock_data import charger_json

# type de séance -> type de salle nécessaire
TYPE_SALLE = {"CM": "Amphithéâtre", "TD": "Salle TD", "TP": "Salle TP"}


def generer_emploi_du_temps():
    time.sleep(1.5)     # simule un calcul long (à supprimer : sert à voir la barre de progression)

    groupes = {g["id"]: g for g in charger_json("groupes.json")}
    salles = charger_json("salles.json")
    occupe = set()      # éléments ("enseignant"|"groupe"|"salle", id, jour, heure_debut) déjà pris
    charge = {}         # (groupe_id, jour) -> nombre de séances déjà placées ce jour-là
    seances, non_planifiees = [], []

    for aff in charger_json("affectations.json"):
        effectif = groupes.get(aff["groupe_id"], {}).get("effectif", 0)
        type_salle = TYPE_SALLE[aff["type"]]
        # salles adaptées, de la plus petite à la plus grande (on ne gaspille pas un amphi pour un TD)
        candidates = sorted([s for s in salles if s["type"] == type_salle and s["capacite"] >= effectif],
                            key=lambda s: s["capacite"])

        for _ in range(aff.get("nb_seances", 1)):
            if not candidates:
                non_planifiees.append({"seance": {k: aff[k] for k in ("module_id", "enseignant_id", "groupe_id", "type")},
                                       "raison": f"Aucune salle de type « {type_salle} » avec au moins {effectif} places"})
                continue
            # on préfère les jours où le groupe a le moins de séances (répartition équilibrée)
            creneaux = sorted([(j, d, f) for j in JOURS for d, f in horaires()],
                              key=lambda c: charge.get((aff["groupe_id"], c[0]), 0))
            placee = False
            for jour, debut, fin in creneaux:
                if ("enseignant", aff["enseignant_id"], jour, debut) in occupe:
                    continue
                if ("groupe", aff["groupe_id"], jour, debut) in occupe:
                    continue
                salle = next((s for s in candidates if ("salle", s["id"], jour, debut) not in occupe), None)
                if salle is None:
                    continue
                for cle in (("enseignant", aff["enseignant_id"]), ("groupe", aff["groupe_id"]), ("salle", salle["id"])):
                    occupe.add((cle[0], cle[1], jour, debut))
                charge[(aff["groupe_id"], jour)] = charge.get((aff["groupe_id"], jour), 0) + 1
                seances.append({"id": f"E{len(seances) + 1:03d}", "module_id": aff["module_id"],
                                "enseignant_id": aff["enseignant_id"], "groupe_id": aff["groupe_id"],
                                "salle_id": salle["id"], "jour": jour, "heure_debut": debut,
                                "heure_fin": fin, "type": aff["type"]})
                placee = True
                break
            if not placee:
                non_planifiees.append({"seance": {k: aff[k] for k in ("module_id", "enseignant_id", "groupe_id", "type")},
                                       "raison": "Aucun créneau libre : enseignant, groupe et salle ne sont jamais disponibles ensemble"})

    return {"emploi_du_temps": seances, "conflits": detecter_conflits(seances),
            "non_planifiees": non_planifiees}


def detecter_conflits(seances):
    """Retourne la liste des conflits : chevauchements (salle, enseignant, groupe) et capacité."""
    salles = {s["id"]: s for s in charger_json("salles.json")}
    groupes = {g["id"]: g for g in charger_json("groupes.json")}
    users = {u["id"]: u for u in charger_json("utilisateurs.json")}
    noms = {
        "salle": lambda i: salles.get(i, {}).get("nom", i),
        "groupe": lambda i: groupes.get(i, {}).get("nom", i),
        "enseignant": lambda i: f"{users[i]['prenom']} {users[i]['nom']}" if i in users else i,
    }
    conflits = []
    for type_, cle in (("salle", "salle_id"), ("enseignant", "enseignant_id"), ("groupe", "groupe_id")):
        par_case = {}
        for s in seances:
            par_case.setdefault((s[cle], s["jour"], s["heure_debut"]), []).append(s)
        for (ident, jour, debut), liste in par_case.items():
            if len(liste) > 1:
                conflits.append({
                    "type": type_,
                    "details": f"{type_.capitalize()} « {noms[type_](ident)} » : {len(liste)} séances en même temps le {jour} à {debut}",
                    "seances": liste,
                })
    for s in seances:
        salle, groupe = salles.get(s["salle_id"]), groupes.get(s["groupe_id"])
        if salle and groupe and salle["capacite"] < groupe["effectif"]:
            conflits.append({
                "type": "capacité",
                "details": f"La salle « {salle['nom']} » ({salle['capacite']} places) est trop petite pour le groupe « {groupe['nom']} » ({groupe['effectif']} étudiants)",
                "seances": [s],
            })
    return conflits