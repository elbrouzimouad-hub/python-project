"""Planification hebdomadaire. Chaque affectation occupe un seul créneau."""

from collections import defaultdict

from models.constants import CRENEAUX_STANDARDS as CRENEAUX
from models.salle import Salle

JOURS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi")


def capacite_suffisante(capacite, effectif):
    return capacite >= effectif


class Generator:
    """Manipule les dictionnaires du contrat et utilise Salle pour les règles métier."""

    def __init__(self, groupes, equipements_par_seance=None, *,
                 indisponibilites=(), reservations=(), creneaux=CRENEAUX, materiel=(), materiel_reserve=()):
        self.creneaux = tuple(creneaux)
        self.groupes = {g["id"]: g for g in groupes}
        self.equipements_par_seance = equipements_par_seance or {}
        self.materiel = {m["id"]: m for m in materiel}
        self.indisponibilites = set(indisponibilites)
        self.reservations = set(reservations)
        self.materiel_reserve = set(materiel_reserve)
        self.charger_planning([], [])

    def charger_planning(self, planning, affectations, attributions=None):
        """Les attributions associent une séance à ses exemplaires de matériel mobile."""
        self.planning = list(planning)
        self.affectations = {a["id"]: a for a in affectations}
        self.attributions = dict(attributions or {})

    def salle_occupee(self, salle_id, jour, creneau):
        if (salle_id, jour, creneau) in self.reservations:
            return True
        return any(l["salle_id"] == salle_id and l["jour"] == jour and l["creneau"] == creneau
                   for l in self.planning)

    def _raison_conflit(self, salle_id, prof_id, groupe_id, jour, creneau):
        if (prof_id, jour, creneau) in self.indisponibilites:
            return "Enseignant indisponible"
        if self.salle_occupee(salle_id, jour, creneau):
            return "Salle occupée"
        for ligne in self.planning:
            if ligne["jour"] != jour or ligne["creneau"] != creneau:
                continue
            if ligne["groupe_id"] == groupe_id:
                return "Groupe occupé"
            seance = self.affectations.get(ligne["seance_id"])
            if seance and seance["prof_id"] == prof_id:
                return "Enseignant occupé"
        return None

    def verifier_conflit(self, salle_id, prof_id, groupe_id, jour, creneau):
        return self._raison_conflit(salle_id, prof_id, groupe_id, jour, creneau) is not None

    def _choisir_materiel(self, salle, requis, occupes):
        """Retourne les exemplaires à apporter, [] si le fixe suffit, None si impossible."""
        types = sorted({t.strip().lower() for t in requis if t.strip()})
        choisis = []
        for type_ in types:
            if salle.a_equipement(type_):
                continue
            exemplaire = next((identifiant for identifiant, m in self.materiel.items()
                               if m["type"].strip().lower() == type_ and identifiant not in occupes), None)
            if exemplaire is None:
                return None
            choisis.append(exemplaire)
        return choisis

    def _materiel_occupe(self, jour, creneau):
        occupes = {i for i, j, c in self.materiel_reserve if (j, c) == (jour, creneau)}
        for ligne in self.planning:
            if (ligne["jour"], ligne["creneau"]) == (jour, creneau):
                occupes.update(self.attributions.get(ligne["seance_id"], ()))
        return occupes

    def materiel_pour_salle(self, salle, jour, creneau, requis):
        return self._choisir_materiel(Salle.from_dict(salle), requis, self._materiel_occupe(jour, creneau))

    def repartir_materiel(self, planning, salles, precedentes=None):
        """Réserve d'abord les exemplaires déjà affectés et encore utilisables."""
        locaux = {s["id"]: Salle.from_dict(s) for s in salles}
        occupes = defaultdict(set)
        for identifiant, jour, creneau in self.materiel_reserve:
            occupes[jour, creneau].add(identifiant)
        resultat = {}
        a_completer = []
        for ligne in planning:
            seance = ligne["seance_id"]
            case = (ligne["jour"], ligne["creneau"])
            salle = locaux.get(ligne["salle_id"])
            if salle is None:
                continue
            requis = self.equipements_par_seance.get(seance, ())
            anciens = (precedentes or {}).get(seance, ())
            manquants = {t.strip().lower() for t in requis if not salle.a_equipement(t)}
            gardes = []
            for identifiant in anciens:
                article = self.materiel.get(identifiant)
                if article and identifiant not in occupes[case]:
                    type_ = article["type"].strip().lower()
                    if type_ in manquants:
                        gardes.append(identifiant)
                        occupes[case].add(identifiant)
                        manquants.remove(type_)
            if gardes:
                resultat[seance] = gardes
            if manquants:
                a_completer.append((seance, case, salle, manquants))
        for seance, case, salle, requis in a_completer:
            mobiles = self._choisir_materiel(salle, requis, occupes[case])
            if mobiles:
                resultat.setdefault(seance, []).extend(mobiles)
                occupes[case].update(mobiles)
        return resultat

    def rechercher_salles_disponibles(self, salles, jour, creneau,
                                      capacite_min=0, equipements_requis=()):
        occupes = self._materiel_occupe(jour, creneau)
        resultat = []
        for ligne in salles:
            salle = Salle.from_dict(ligne)
            if (salle.peut_accueillir(capacite_min)
                    and not self.salle_occupee(salle.id, jour, creneau)
                    and self._choisir_materiel(salle, equipements_requis, occupes) is not None):
                resultat.append(salle.id)
        return resultat

    def generer(self, affectations, salles, *, planning_fixe=(), cases=None, attributions=None):
        """Place les séances restantes autour des séances fixes, sans accès au stockage."""
        self.charger_planning(planning_fixe, affectations, attributions)
        self.attributions = self.repartir_materiel(self.planning, salles, self.attributions)
        deja_placees = {l["seance_id"] for l in self.planning}
        prochain_id = 1 + max((l["id"] for l in self.planning if isinstance(l["id"], int)), default=0)
        cases = list(cases) if cases is not None else [(j, c) for j in JOURS for c in self.creneaux]
        salles_triees = sorted((Salle.from_dict(s) for s in salles), key=lambda s: s.capacite)
        conflits, non_places = [], []
        for seance in self.affectations.values():
            identifiant = seance["id"]
            if identifiant in deja_placees:
                continue
            groupe = self.groupes.get(seance["groupe_id"])
            if groupe is None:
                non_places.append({"seance_id": identifiant, "raison": "Groupe introuvable"})
                continue
            requis = self.equipements_par_seance.get(identifiant, ())
            candidates = [s for s in salles_triees if s.peut_accueillir(groupe["effectif"])
                          and self._choisir_materiel(s, requis, ()) is not None]
            if not candidates:
                non_places.append({"seance_id": identifiant, "raison":
                    f"Aucune salle adaptée : effectif {groupe['effectif']}, équipements demandés {list(requis)}."})
                continue
            place = self._trouver_place(seance, candidates, requis, cases, conflits)
            if place is None:
                non_places.append({"seance_id": identifiant, "raison": "Aucun créneau compatible dans ce planning."})
                continue
            salle_id, jour, creneau, mobiles = place
            self.planning.append({"id": prochain_id, "seance_id": identifiant, "groupe_id": groupe["id"],
                                  "salle_id": salle_id, "jour": jour, "creneau": creneau})
            if mobiles:
                self.attributions[identifiant] = mobiles
            prochain_id += 1
        return {"planning": self.planning, "conflits": conflits, "non_places": non_places}

    def _trouver_place(self, seance, candidates, requis, cases, conflits):
        for jour, creneau in cases:
            occupes = self._materiel_occupe(jour, creneau)
            for salle in candidates:
                raison = self._raison_conflit(salle.id, seance["prof_id"], seance["groupe_id"], jour, creneau)
                if raison is None:
                    mobiles = self._choisir_materiel(salle, requis, occupes)
                    if mobiles is not None:
                        return salle.id, jour, creneau, mobiles
                    raison = "Matériel mobile occupé"
                conflits.append({"seance_id": seance["id"], "salle_id": salle.id, "jour": jour,
                                 "creneau": creneau, "raison": raison})
                if raison in ("Groupe occupé", "Enseignant occupé", "Enseignant indisponible"):
                    break
        return None

    def reajuster_absence(self, prof_id, jour, creneau, salles, cases):
        """Déplace les seules séances publiées touchées. Aucune solution directe donne None."""
        ancien = self.planning
        fixes, publiees = [], []
        for ligne in ancien:
            seance = self.affectations.get(ligne["seance_id"])
            if seance is None:
                raise ValueError("Une affectation du planning est introuvable.")
            publiees.append(seance)
            if (seance["prof_id"], ligne["jour"], ligne["creneau"]) != (prof_id, jour, creneau):
                fixes.append(ligne)
        if len(fixes) == len(ancien):
            return ancien
        affectations, attributions = self.affectations.values(), self.attributions
        rapport = self.generer(publiees, salles, planning_fixe=fixes, cases=cases, attributions=attributions)
        if rapport["non_places"]:
            self.charger_planning(ancien, affectations, attributions)
            return None
        places = {l["seance_id"]: l for l in rapport["planning"]}
        nouveau = [{**places[l["seance_id"]], "id": l["id"]} for l in ancien]
        self.charger_planning(nouveau, affectations, self.attributions)
        return nouveau

    def analyser_planning(self, planning, affectations, salles, attributions=None):
        """Contrôle les contraintes du planning, y compris l'unicité des séances et du matériel."""
        par_affectation = {a["id"]: a for a in affectations}
        par_salle = {s["id"]: Salle.from_dict(s) for s in salles}
        if attributions is None:
            attributions = self.repartir_materiel(planning, salles)
        occupations = defaultdict(list)
        seances_vues, ids_vus = set(), set()
        conflits = []
        for ligne in planning:
            jour, creneau = ligne["jour"], ligne["creneau"]
            groupe_id, salle_id, seance_id = ligne["groupe_id"], ligne["salle_id"], ligne["seance_id"]
            seance = par_affectation.get(seance_id)
            salle, groupe = par_salle.get(salle_id), self.groupes.get(groupe_id)
            raisons = []
            ressources = [("Salle", salle_id), ("Groupe", groupe_id)]
            if seance_id in seances_vues or ligne["id"] in ids_vus:
                raisons.append("Séance ou identifiant de planning en double")
            seances_vues.add(seance_id)
            ids_vus.add(ligne["id"])
            if seance is None or salle is None or groupe is None:
                raisons.append("Affectation, groupe ou salle introuvable")
            if jour not in JOURS or creneau not in self.creneaux:
                raisons.append("Jour ou créneau hors calendrier")
            if seance:
                prof_id = seance["prof_id"]
                ressources.append(("Enseignant", prof_id))
                if seance["groupe_id"] != groupe_id:
                    raisons.append("Groupe différent de l’affectation")
                if (prof_id, jour, creneau) in self.indisponibilites:
                    raisons.append("Enseignant indisponible")
            if (salle_id, jour, creneau) in self.reservations:
                raisons.append("Salle réservée")
            if salle and groupe and not salle.peut_accueillir(groupe["effectif"]):
                raisons.append("Capacité insuffisante")
            mobiles = attributions.get(seance_id, ())
            types = set()
            for identifiant in mobiles:
                article = self.materiel.get(identifiant)
                if article is None:
                    raisons.append("Matériel mobile introuvable")
                else:
                    types.add(article["type"].strip().lower())
                if (identifiant, jour, creneau) in self.materiel_reserve:
                    raisons.append("Matériel mobile réservé")
                ressources.append(("Matériel mobile", identifiant))
            requis = self.equipements_par_seance.get(seance_id, ())
            if salle and any(not salle.a_equipement(t) and t.strip().lower() not in types for t in requis):
                raisons.append("Équipement manquant")
            for raison in raisons:
                conflits.append({"type": raison, "details": f"{jour} · {creneau}", "seances": [ligne]})
            for nature, identifiant in ressources:
                occupations[nature, identifiant, jour, creneau].append(ligne)
        for (nature, identifiant, jour, creneau), lignes in occupations.items():
            if len(lignes) > 1:
                conflits.append({"type": nature, "details": f"{identifiant} · {jour} · {creneau}", "seances": lignes})
        return conflits
