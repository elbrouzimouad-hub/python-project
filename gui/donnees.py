"""Adaptation des formulaires et du calendrier aux services du contrat."""
from datetime import date, datetime, timedelta

from gui.session_etablissement import gestion, verrou
from models.emploi_du_temps import EmploiDuTemps
from services import plannings
from services.calendrier import lire_creneaux
from services.etablissements import hacher
from services.generator import Generator, JOURS

GROUPES_ETUDIANTS = "groupes_etudiants.json"
BESOINS = "besoins_equipements.json"
SUIVI = "suivi_reservations.json"


def charger_json(fichier):
    with verrou():
        if fichier == "emplois_du_temps.json":
            return planning_semaine()
        lignes = gestion().charger(fichier)
        if fichier == "utilisateurs.json":
            groupes = {r["id"]: r["groupe_id"] for r in gestion().charger(GROUPES_ETUDIANTS)}
            for u in lignes:
                if u["id"] in groupes:
                    u["groupe_id"] = groupes[u["id"]]
        if fichier == "affectations.json":
            besoins = {r["id"]: r["equipements_requis"] for r in gestion().charger(BESOINS)}
            for a in lignes:
                if a["id"] in besoins:
                    a["equipements_requis"] = besoins[a["id"]]
        return lignes


def _ecrire_avec_lien(fonction, ligne, fichier_lien, cle):
    """Enregistre le champ facultatif séparément des clés du contrat."""
    donnees = dict(ligne)
    valeur = donnees.pop(cle, None)
    ancien = gestion().charger(fichier_lien)
    nouveaux = [r for r in ancien if r["id"] != donnees["id"]]
    if valeur:
        nouveaux.append({"id": donnees["id"], cle: valeur})
    if nouveaux == ancien:
        return fonction(donnees)
    if not gestion().sauvegarder(fichier_lien, nouveaux):
        return False
    try:
        ok = fonction(donnees)
    except Exception:
        gestion().sauvegarder(fichier_lien, ancien)
        raise
    if not ok:
        gestion().sauvegarder(fichier_lien, ancien)
    return ok


def _ecrire_utilisateur(fonction, utilisateur):
    if utilisateur.get("role") != "etudiant":
        utilisateur = {**utilisateur, "groupe_id": None}
    return _ecrire_avec_lien(fonction, utilisateur, GROUPES_ETUDIANTS, "groupe_id")


def ajouter_element(fichier, ligne):
    with verrou():
        if fichier == "utilisateurs.json":
            if any(u["email"].casefold() == ligne["email"].strip().casefold()
                   for u in gestion().charger(fichier)):
                return False
            ligne = {**ligne, "password": hacher(ligne["password"])}
            return _ecrire_utilisateur(lambda u: gestion().ajouter(fichier, u), ligne)
        if fichier == "affectations.json":
            return _ecrire_avec_lien(lambda a: gestion().ajouter(fichier, a), ligne, BESOINS, "equipements_requis")
        return gestion().ajouter(fichier, ligne)


def _materiel_publie(identifiant):
    seances = (lien for semaine in gestion().charger(plannings.FICHIER) for lien in semaine["materiel"])
    return (any(identifiant in lien["materiel_ids"] for lien in seances)
            or any(identifiant in r.get("materiel_ids", ()) for r in gestion().charger(SUIVI)))


def modifier_element(fichier, identifiant, ligne):
    with verrou():
        if fichier == "utilisateurs.json":
            compte = next((u for u in charger_json(fichier) if u["id"] == identifiant), None)
            if compte is None:
                return False
            email = ligne.get("email", compte["email"]).strip().casefold()
            if any(u["id"] != identifiant and u["email"].casefold() == email
                   for u in gestion().charger(fichier)):
                return False
            if ligne.get("password"):
                ligne = {**ligne, "password": hacher(ligne["password"])}
            else:
                ligne = {k: v for k, v in ligne.items() if k != "password"}
            return _ecrire_utilisateur(lambda u: gestion().modifier(fichier, identifiant, u), {**compte, **ligne})
        if fichier == "affectations.json" and "equipements_requis" in ligne:
            return _ecrire_avec_lien(lambda a: gestion().modifier(fichier, identifiant, a),
                                     {**ligne, "id": identifiant}, BESOINS, "equipements_requis")
        if fichier == "materiel.json" and "type" in ligne:
            article = gestion().rechercher_par_id(fichier, identifiant)
            if article and ligne["type"].strip().lower() != article["type"].strip().lower() and _materiel_publie(identifiant):
                return False
        return gestion().modifier(fichier, identifiant, ligne)


def supprimer_element(fichier, identifiant):
    with verrou():
        references = {
            "utilisateurs.json": [("affectations.json", "prof_id"), ("reservations.json", "prof_id"),
                                  ("indisponibilites.json", "prof_id")],
            "filieres.json": [("groupes.json", "filiere_id"), ("modules.json", "filiere_id")],
            "groupes.json": [("affectations.json", "groupe_id"), ("emplois_du_temps.json", "groupe_id"),
                             (GROUPES_ETUDIANTS, "groupe_id")],
            "modules.json": [("affectations.json", "module_id")],
            "salles.json": [("emplois_du_temps.json", "salle_id"), ("reservations.json", "salle_id")],
            "affectations.json": [("emplois_du_temps.json", "seance_id")],
        }
        for cible, cle in references.get(fichier, ()):
            lignes = gestion().charger(cible)
            if cible == "emplois_du_temps.json":
                lignes.extend(l for semaine in gestion().charger(plannings.FICHIER) for l in semaine["planning"])
            if any(r.get(cle) == identifiant for r in lignes):
                return False
        if fichier == "materiel.json" and _materiel_publie(identifiant):
            return False
        retirer = lambda _: gestion().supprimer(fichier, identifiant)
        if fichier == "utilisateurs.json":
            return _ecrire_utilisateur(retirer, {"id": identifiant})
        if fichier == "affectations.json":
            return _ecrire_avec_lien(retirer, {"id": identifiant}, BESOINS, "equipements_requis")
        return gestion().supprimer(fichier, identifiant)


def horaires():
    return [tuple(c.split("-")) for c in lire_creneaux(gestion())]


def lundi_de_semaine(reference=None):
    reference = reference or date.today()
    return reference - timedelta(days=reference.weekday())


def moteur_semaine(reference=None):
    lundi = lundi_de_semaine(reference)

    def contraintes(lignes, cle):
        resultat = set()
        for ligne in lignes:
            decalage = (date.fromisoformat(ligne["date"]) - lundi).days
            if 0 <= decalage < len(JOURS):
                resultat.add((ligne[cle], JOURS[decalage], ligne["creneau"]))
        return resultat

    validees = [r for r in gestion().charger("reservations.json") if r["statut"] == "validee"]
    indispos = gestion().charger("indisponibilites.json")
    besoins = {r["id"]: r["equipements_requis"] for r in gestion().charger(BESOINS)}
    suivi = {r["id"]: r for r in gestion().charger(SUIVI)}
    mobiles_reserves = [{**r, "materiel_id": i} for r in validees
                        for i in suivi.get(r["id"], {}).get("materiel_ids", ())]
    return Generator(gestion().charger("groupes.json"), besoins, materiel=gestion().charger("materiel.json"),
                     materiel_reserve=contraintes(mobiles_reserves, "materiel_id"),
                     creneaux=lire_creneaux(gestion()), indisponibilites=contraintes(indispos + validees, "prof_id"),
                     reservations=contraintes(validees, "salle_id"))


def seances_affichees(planning, affectations, attributions=None):
    par_id = {a["id"]: a for a in affectations}
    materiel = {m["id"]: m["nom"] for m in gestion().charger("materiel.json")} if attributions else {}
    resultat = []
    for ligne in planning:
        affectation = par_id.get(ligne["seance_id"], {})
        debut, fin = ligne["creneau"].split("-")
        seance = {**ligne, "heure_debut": debut, "heure_fin": fin,
                  "prof_id": affectation.get("prof_id", ""), "module_id": affectation.get("module_id", ligne["seance_id"]),
                  "type": affectation.get("type", "Affectation introuvable")}
        ids = (attributions or {}).get(ligne["seance_id"])
        if ids:
            seance["materiel_mobile"] = [materiel.get(i, str(i)) for i in ids]
        resultat.append(seance)
    return resultat


def planning_semaine(reference=None):
    with verrou():
        planning, _ = plannings.lire_semaine(gestion(), lundi_de_semaine(reference))
        return planning


def moteur_du_planning(reference):
    """Charge les exemplaires réservés pour cette semaine et cet établissement."""
    with verrou():
        moteur = moteur_semaine(reference)
        planning, attributions = plannings.lire_semaine(gestion(), lundi_de_semaine(reference))
        if attributions is None:
            attributions = moteur.repartir_materiel(planning, gestion().charger("salles.json"))
        moteur.charger_planning(planning, gestion().charger("affectations.json"), attributions)
        return moteur


def planning_affiche(reference=None):
    with verrou():
        moteur = moteur_du_planning(reference)
        return seances_affichees(moteur.planning, moteur.affectations.values(), moteur.attributions)


def generer_emploi_du_temps(reference=None):
    with verrou():
        return moteur_semaine(reference).generer(gestion().charger("affectations.json"), gestion().charger("salles.json"))


def analyser_planning(planning, reference=None, attributions=None):
    with verrou():
        affectations = gestion().charger("affectations.json")
        conflits = moteur_semaine(reference).analyser_planning(planning, affectations, gestion().charger("salles.json"), attributions)
        return [{**c, "seances": seances_affichees(c["seances"], affectations)} for c in conflits]


def enregistrer_planning(planning, reference=None):
    with verrou():
        try:
            planning = [EmploiDuTemps.from_dict(ligne).to_dict() for ligne in planning]
        except (TypeError, KeyError, ValueError):
            return False
        moteur = moteur_semaine(reference)
        salles = gestion().charger("salles.json")
        lundi = lundi_de_semaine(reference)
        ancien, precedentes = plannings.lire_semaine(gestion(), lundi)
        positions = {l["seance_id"]: l for l in ancien}
        a_garder = {l["seance_id"]: (precedentes or {}).get(l["seance_id"], [])
                    for l in planning if l == positions.get(l["seance_id"])}
        attributions = moteur.repartir_materiel(planning, salles, a_garder)
        if moteur.analyser_planning(planning, gestion().charger("affectations.json"), salles, attributions):
            return False
        return plannings.publier_semaine(gestion(), lundi, planning, attributions)


def reajuster_indisponibilite(prof_id, reference, creneau):
    """Déplace uniquement les séances publiées touchées. La décision se fait sous le verrou de l'école."""
    with verrou():
        moteur = moteur_du_planning(reference)
        ancien = moteur.planning
        lundi = lundi_de_semaine(reference)
        maintenant = datetime.now()
        cases = [(j, c) for n, j in enumerate(JOURS) for c in moteur.creneaux
                 if datetime.fromisoformat(f"{lundi + timedelta(days=n)}T{c.split('-')[0]}") >= maintenant]
        try:
            nouveau = moteur.reajuster_absence(prof_id, JOURS[reference.weekday()], creneau,
                                               gestion().charger("salles.json"), cases)
        except ValueError as erreur:
            return False, f"L’administration doit vérifier le planning. {erreur}"
        if nouveau == ancien:
            return True, "Aucune séance à déplacer."
        if nouveau is None:
            return False, "Aucun déplacement direct possible. L’administration doit revoir le planning de cette semaine."
        if not enregistrer_planning(nouveau, reference):
            return False, "Le nouveau planning n’a pas pu être publié. L’administration doit vérifier cette semaine."
        return True, f"Planning de la semaine du {lundi} réajusté automatiquement."
