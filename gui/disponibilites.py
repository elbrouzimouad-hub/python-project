"""Actions de la vue des salles. La disponibilité est calculée par le Generator de la semaine."""
from datetime import date

from config import JOURS, STATUTS
from gui.donnees import SUIVI, gestion, horaires, moteur_du_planning, reajuster_indisponibilite, verrou

NOMS_JOURS = (*JOURS, "Dimanche")


def libelles_creneaux():
    return [f"{debut} - {fin}" for debut, fin in horaires()]


def decouper_creneau(libelle):
    return tuple(partie.strip() for partie in libelle.split("-"))


def jour_de_date(date_iso):
    return NOMS_JOURS[date.fromisoformat(date_iso).weekday()]


def prochain_id(lignes, prefixe):
    numeros = [str(r["id"])[len(prefixe):] for r in lignes if str(r["id"]).startswith(prefixe)]
    return f"{prefixe}{1 + max((int(n) for n in numeros if n.isdigit()), default=0):03d}"


def _moteur_du_planning(date_iso):
    return moteur_du_planning(date.fromisoformat(date_iso))


def salles_libres(date_iso, heure_debut, capacite_min=0, equipement=None):
    jour = jour_de_date(date_iso)
    creneau = next((f"{d}-{f}" for d, f in horaires() if d == heure_debut), None)
    if jour not in JOURS or not creneau:
        return []
    with verrou():
        salles = gestion().charger("salles.json")
        moteur = _moteur_du_planning(date_iso)
        ids = set(moteur.rechercher_salles_disponibles(salles, jour, creneau, capacite_min,
                                                       [equipement] if equipement else []))
    return sorted((s for s in salles if s["id"] in ids), key=lambda s: s["capacite"])


def salle_est_libre(salle_id, date_iso, heure_debut):
    return any(s["id"] == salle_id for s in salles_libres(date_iso, heure_debut))


def tous_les_equipements():
    with verrou():
        noms = [e for s in gestion().charger("salles.json") for e in s.get("equipements", [])]
        noms.extend(m["type"] for m in gestion().charger("materiel.json"))
        par_type = {nom.strip().lower(): nom.strip() for nom in noms}
        return [par_type[cle] for cle in sorted(par_type)]


def reservations_affichees():
    """Le suivi conserve les motifs et l'historique des refus hors du JSON du contrat."""
    with verrou():
        actives = gestion().charger("reservations.json")
        suivi = {r["id"]: r for r in gestion().charger(SUIVI)}
        materiel = {m["id"]: m["nom"] for m in gestion().charger("materiel.json")}
        resultat = []
        for r in actives:
            info = suivi.pop(r["id"], {})
            resultat.append({**r, "motif": info.get("motif", ""), "equipement": info.get("equipement", ""),
                             "materiel_mobile": [materiel.get(i, str(i)) for i in info.get("materiel_ids", ())]})
        for info in suivi.values():
            if "refusee" in info:
                resultat.append({**info["refusee"], "statut": STATUTS["REFUSEE"], "motif": info["motif"]})
        return resultat


def creer_reservation(enseignant_id, salle_id, date_iso, creneau, motif, equipement=None):
    debut, fin = decouper_creneau(creneau)
    with verrou():
        if (debut, fin) not in horaires() or not any(s["id"] == salle_id for s in salles_libres(date_iso, debut, equipement=equipement)):
            return False, "La salle ou l’équipement demandé est indisponible à ce créneau."
        avant = gestion().charger(SUIVI)
        identifiant = prochain_id(gestion().charger("reservations.json") + avant, "RES")
        ligne = {"id": identifiant, "prof_id": enseignant_id, "salle_id": salle_id,
                 "date": date_iso, "creneau": f"{debut}-{fin}", "statut": STATUTS["EN_ATTENTE"]}
        info = {"id": identifiant, "motif": motif}
        if equipement:
            info["equipement"] = equipement
        if not gestion().sauvegarder(SUIVI, avant + [info]):
            return False, "Le motif n'a pas pu être enregistré."
        if not gestion().ajouter("reservations.json", ligne):
            gestion().sauvegarder(SUIVI, avant)
            return False, "La réservation n'a pas pu être enregistrée."
    return True, "Demande envoyée à l'administration"


def changer_statut_reservation(reservation_id, nouveau_statut):
    with verrou():
        r = gestion().rechercher_par_id("reservations.json", reservation_id)
        if not r or r["statut"] != STATUTS["EN_ATTENTE"]:
            return False, "Cette demande a déjà été traitée ou annulée."
        if nouveau_statut == STATUTS["ACCEPTEE"]:
            moteur = _moteur_du_planning(r["date"])
            if moteur.verifier_conflit(r["salle_id"], r["prof_id"], None, jour_de_date(r["date"]), r["creneau"]):
                return False, "Impossible d'accepter : la salle ou l'enseignant est indisponible."
            info = gestion().rechercher_par_id(SUIVI, reservation_id)
            requis = [info["equipement"]] if info and info.get("equipement") else []
            salle = gestion().rechercher_par_id("salles.json", r["salle_id"])
            if salle is None:
                return False, "Salle introuvable."
            mobiles = moteur.materiel_pour_salle(salle, jour_de_date(r["date"]), r["creneau"], requis)
            if mobiles is None:
                return False, "L’équipement demandé est déjà attribué ou indisponible."
            avant = gestion().charger(SUIVI)
            if mobiles and not gestion().modifier(SUIVI, reservation_id, {"materiel_ids": mobiles}):
                return False, "L’attribution du matériel a échoué."
            try:
                accepte = gestion().modifier("reservations.json", reservation_id, {"statut": nouveau_statut})
            except Exception:
                if mobiles:
                    gestion().sauvegarder(SUIVI, avant)
                raise
            if accepte:
                return True, "Réservation acceptée"
            if mobiles:
                gestion().sauvegarder(SUIVI, avant)
        elif nouveau_statut == STATUTS["REFUSEE"]:
            avant = gestion().charger(SUIVI)
            motif = next((x["motif"] for x in avant if x["id"] == reservation_id), "")
            archive = {"id": reservation_id, "motif": motif, "refusee": r}
            apres = [x for x in avant if x["id"] != reservation_id] + [archive]
            if gestion().sauvegarder(SUIVI, apres):
                if gestion().supprimer("reservations.json", reservation_id):
                    return True, "Réservation refusée"
                gestion().sauvegarder(SUIVI, avant)
    return False, "Le nouveau statut n'a pas été enregistré."


def supprimer_reservation(reservation_id):
    with verrou():
        r = gestion().rechercher_par_id("reservations.json", reservation_id)
        if not r or r["statut"] != STATUTS["EN_ATTENTE"]:
            return False
        if not gestion().supprimer("reservations.json", reservation_id):
            return False
        gestion().supprimer(SUIVI, reservation_id)
        return True


def creer_indisponibilite(enseignant_id, date_iso, creneau, motif):
    try:
        reference = date.fromisoformat(date_iso)
    except (TypeError, ValueError):
        return False, "Date invalide (AAAA-MM-JJ).", False
    if reference < date.today():
        return False, "Choisissez aujourd’hui ou une date future.", False
    jour = jour_de_date(date_iso)
    creneau = "-".join(decouper_creneau(creneau))
    if jour not in JOURS or creneau not in {f"{d}-{f}" for d, f in horaires()}:
        return False, "Choisissez un jour et un créneau du planning.", False
    with verrou():
        lignes = gestion().charger("indisponibilites.json")
        if any((r["prof_id"], r["date"], r["creneau"]) == (enseignant_id, date_iso, creneau) for r in lignes):
            return False, "Cette indisponibilité est déjà signalée.", False
        ligne = {"id": prochain_id(lignes, "D"), "prof_id": enseignant_id, "date": date_iso,
                 "creneau": creneau, "motif": motif}
        if not gestion().ajouter("indisponibilites.json", ligne):
            return False, "L'indisponibilité n'a pas été enregistrée.", False
        ajuste, message = reajuster_indisponibilite(enseignant_id, reference, creneau)
        return True, f"Indisponibilité enregistrée. {message}", not ajuste


def supprimer_indisponibilite(indisponibilite_id):
    with verrou():
        return gestion().supprimer("indisponibilites.json", indisponibilite_id)
