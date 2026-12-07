"""Publications hebdomadaires de l'établissement. L'emploi du temps initial sert de modèle."""

FICHIER = "plannings_semaines.json"


def lire_semaine(gestion, lundi):
    semaine = gestion.rechercher_par_id(FICHIER, lundi.isoformat())
    if semaine is None:
        return gestion.charger("emplois_du_temps.json"), None
    attributions = {r["seance_id"]: r["materiel_ids"] for r in semaine["materiel"]}
    return semaine["planning"], attributions


def publier_semaine(gestion, lundi, planning, attributions):
    """Une seule écriture atomique publie à la fois les créneaux et les exemplaires réservés."""
    cle = lundi.isoformat()
    semaines = [s for s in gestion.charger(FICHIER) if s["id"] != cle]
    materiel = [{"seance_id": identifiant, "materiel_ids": ids} for identifiant, ids in attributions.items()]
    semaines.append({"id": cle, "planning": planning, "materiel": materiel})
    return gestion.sauvegarder(FICHIER, semaines)
