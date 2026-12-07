"""Régression des trois extensions sur des établissements et des semaines isolés."""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from gui import disponibilites, donnees
from gui.components import TableauDonnees
from services.backup import sauvegarder_espace
from services.etablissements import Annuaire
from services.json_manager import JSONManager


class TestIntegrationS5(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.racine = Path(tmp.name)
        self.annuaire = Annuaire(self.racine / "data")
        self.espace = self.annuaire.ouvrir("fstt")
        session = patch("gui.session_etablissement.espace_actif", return_value=self.espace)
        session.start()
        self.addCleanup(session.stop)
        self.m = self.espace.gestion
        self.lundi = date.today() + timedelta(days=7 - date.today().weekday())
        self.c1 = "09:00-10:30"
        self.c2 = "10:45-12:15"
        self.m.sauvegarder("creneaux.json", [{"id": c} for c in (self.c1, self.c2)])
        self.groupes = [{"id": "G1", "nom": "G1", "effectif": 30, "filiere_id": "F"},
                        {"id": "G2", "nom": "G2", "effectif": 30, "filiere_id": "F"}]
        self.salles = [{"id": i, "nom": i, "type": "cours", "capacite": 30, "equipements": []}
                       for i in ("S1", "S2")]
        self.m.sauvegarder("groupes.json", self.groupes)
        self.m.sauvegarder("salles.json", self.salles)
        for i in ("1", "2"):
            ligne = {"id": "A"+i, "prof_id": "P"+i, "groupe_id": "G"+i,
                     "module_id": "M", "duree": 90, "type": "TD", "equipements_requis": ["Projecteur"]}
            self.assertTrue(donnees.ajouter_element("affectations.json", ligne))
        self.mobile("M1")

    def mobile(self, identifiant):
        self.assertTrue(donnees.ajouter_element("materiel.json",
                        {"id": identifiant, "nom": "Valise "+identifiant, "type": "projecteur"}))

    def publier(self):
        rapport = donnees.generer_emploi_du_temps(self.lundi)
        self.assertEqual(rapport["non_places"], [])
        self.assertTrue(donnees.enregistrer_planning(rapport["planning"], self.lundi))
        return rapport["planning"]

    def test_tableau_admin_affiche_les_donnees_au_chargement(self):
        tableau = TableauDonnees(None, [{"cle": "nom", "titre": "Nom"}], None, None)
        tableau.definir_lignes(self.m.charger("materiel.json"), maj=False)
        self.assertEqual(tableau.compteur.value, "1 élément(s)")
        self.assertEqual(tableau.liste.controls[0].content.controls[0].content.value, "Valise M1")

        self.mobile("M2")
        tableau.definir_lignes(self.m.charger("materiel.json"), maj=False)
        self.assertEqual(tableau.compteur.value, "2 élément(s)")
        self.assertEqual(len(tableau.liste.controls), 2)

    def test_un_exemplaire_usage_exclusif_et_schemas(self):
        p = self.publier()
        self.assertNotEqual(p[0]["creneau"], p[1]["creneau"])
        self.assertTrue(all(set(l) == {"id","seance_id","groupe_id","salle_id","jour","creneau"} for l in p))
        self.assertTrue(all("equipements_requis" not in a for a in self.m.charger("affectations.json")))
        self.assertIn("projecteur", disponibilites.tous_les_equipements())
        self.assertEqual(disponibilites.salles_libres(self.lundi.isoformat(), "09:00", 30, "PROJECTEUR"), [])
        self.assertEqual(donnees.planning_affiche(self.lundi)[0]["materiel_mobile"], ["Valise M1"])
        self.assertFalse(donnees.supprimer_element("materiel.json","M1"))
        self.assertFalse(donnees.modifier_element("materiel.json","M1",{"type":"caméra"}))

    def test_deux_exemplaires_autorisent_deux_seances(self):
        self.mobile("M2")
        p = self.publier()
        self.assertEqual(p[0]["creneau"], p[1]["creneau"])
        self.assertNotEqual(p[0]["salle_id"], p[1]["salle_id"])
        seances = donnees.planning_affiche(self.lundi)
        self.assertEqual({s["materiel_mobile"][0] for s in seances}, {"Valise M1","Valise M2"})
        moteur = donnees.moteur_du_planning(self.lundi)
        invalides = {"A1":["M1"], "A2":["M1"]}
        self.assertTrue(any(c["type"] == "Matériel mobile" for c in
                            moteur.analyser_planning(p,moteur.affectations.values(),self.salles,invalides)))

    def test_fixe_prioritaire_et_meme_casse_que_modele(self):
        self.m.modifier("salles.json","S1",{"equipements":["PROJECTEUR"]})
        self.publier()
        seances = donnees.planning_affiche(self.lundi)
        self.assertNotIn("materiel_mobile", seances[0])
        self.assertEqual(seances[1]["materiel_mobile"], ["Valise M1"])
        self.assertEqual(seances[0]["creneau"], seances[1]["creneau"])

    def test_requis_multiples_et_effectif(self):
        self.m.modifier("salles.json","S1",{"capacite":29,"equipements":["écran"]})
        self.m.modifier("salles.json","S2",{"equipements":["Écran"]})
        self.assertTrue(donnees.modifier_element("affectations.json","A1",
                                                 {"equipements_requis":["Écran","projecteur"]}))
        p = self.publier()
        self.assertEqual(p[0]["salle_id"], "S2")
        self.assertTrue(donnees.modifier_element("affectations.json","A1",{"equipements_requis":["caméra"]}))
        self.assertEqual(donnees.generer_emploi_du_temps(self.lundi)["non_places"][0]["seance_id"],"A1")

    def test_besoin_creation_echouee_et_suppression(self):
        ligne = dict(self.m.charger("affectations.json")[0], id="X", equipements_requis=["Caméra"])
        with patch.object(self.m,"ajouter",return_value=False):
            self.assertFalse(donnees.ajouter_element("affectations.json",ligne))
        self.assertIsNone(self.m.rechercher_par_id(donnees.BESOINS,"X"))
        self.assertTrue(donnees.ajouter_element("affectations.json",ligne))
        self.assertTrue(donnees.supprimer_element("affectations.json","X"))
        self.assertIsNone(self.m.rechercher_par_id(donnees.BESOINS,"X"))

    def test_reservations_en_concurrence_pour_le_meme_mobile(self):
        for i in ("1","2"):
            ok, _ = disponibilites.creer_reservation("R"+i,"S"+i,self.lundi.isoformat(),self.c1,
                                                     "Rattrapage","PROJECTEUR")
            self.assertTrue(ok)
        self.assertTrue(disponibilites.changer_statut_reservation("RES001","validee")[0])
        self.assertFalse(disponibilites.changer_statut_reservation("RES002","validee")[0])
        self.assertEqual(disponibilites.reservations_affichees()[0]["materiel_mobile"],["Valise M1"])
        self.assertFalse(donnees.supprimer_element("materiel.json","M1"))
        self.assertFalse(disponibilites.salles_libres(self.lundi.isoformat(),"09:00",30,"projecteur"))
        self.assertTrue(disponibilites.salles_libres((self.lundi+timedelta(days=7)).isoformat(),"09:00",30,"projecteur"))
        self.assertFalse(any(l["jour"]=="Lundi" and l["creneau"]==self.c1 for l in self.publier()))

    def test_echec_validation_reservation_libere_materiel(self):
        self.assertTrue(disponibilites.creer_reservation("R","S1",self.lundi.isoformat(),self.c1,
                                                        "Rattrapage","projecteur")[0])
        modifier = self.m.modifier
        def simuler_echec(fichier, *args):
            return False if fichier == "reservations.json" else modifier(fichier, *args)
        with patch.object(self.m,"modifier",side_effect=simuler_echec):
            self.assertFalse(disponibilites.changer_statut_reservation("RES001","validee")[0])
        self.assertNotIn("materiel_ids",self.m.charger(donnees.SUIVI)[0])
        self.assertTrue(disponibilites.changer_statut_reservation("RES001","validee")[0])

    def test_ajustement_limite_a_la_semaine_et_aux_seances_publiees(self):
        initial = self.publier()
        self.m.sauvegarder("emplois_du_temps.json",initial)
        self.m.ajouter("affectations.json",dict(self.m.charger("affectations.json")[0],id="NON_PUBLIEE"))
        ok, message, manuel = disponibilites.creer_indisponibilite("P1",self.lundi.isoformat(),self.c1,"Mission")
        self.assertTrue(ok)
        self.assertFalse(manuel)
        self.assertIn("réajusté", message)
        nouveau = donnees.planning_semaine(self.lundi)
        self.assertEqual(nouveau[1],initial[1])
        self.assertEqual(nouveau[0]["id"],initial[0]["id"])
        self.assertNotEqual((nouveau[0]["jour"],nouveau[0]["creneau"]),("Lundi",self.c1))
        self.assertEqual(len(nouveau),2)
        self.assertEqual(donnees.planning_semaine(self.lundi+timedelta(days=7)), initial)
        self.assertEqual(donnees.analyser_planning(nouveau,self.lundi),[])

    def test_impossibilite_conserve_planning_et_absence(self):
        ligne = {"id":1,"jour":"Lundi","creneau":self.c1,"seance_id":"A1","salle_id":"S1","groupe_id":"G1"}
        self.m.sauvegarder("emplois_du_temps.json",[ligne])
        for decalage in range(6):
            for c in (self.c1,self.c2):
                if decalage==0 and c==self.c1:
                    continue
                self.m.ajouter("indisponibilites.json", {"id":f"{decalage}-{c}", "prof_id":"P1",
                                "date":(self.lundi+timedelta(days=decalage)).isoformat(),"creneau":c})
        ok, _, manuel = disponibilites.creer_indisponibilite("P1",self.lundi.isoformat(),self.c1,"Mission")
        self.assertTrue(ok and manuel)
        self.assertEqual(donnees.planning_semaine(self.lundi),[ligne])
        self.assertEqual(len(self.m.charger("indisponibilites.json")),12)
        self.assertFalse(self.m.charger("plannings_semaines.json"))

    def test_echec_publication_auto_preserve_la_version_precedente(self):
        ancien = self.publier()
        with patch.object(self.m,"sauvegarder",return_value=False):
            ok, _, manuel = disponibilites.creer_indisponibilite("P1",self.lundi.isoformat(),self.c1,"Mission")
        self.assertTrue(ok and manuel)
        self.assertEqual(donnees.planning_semaine(self.lundi),ancien)
        self.assertTrue(self.m.charger("indisponibilites.json"))

    def test_relecture_et_refus_doublon_avant_publication(self):
        ancien = self.publier()
        relu = JSONManager(str(self.m.dossier_donnees))
        self.assertEqual(relu.charger("plannings_semaines.json")[0]["planning"],ancien)
        doublon = dict(ancien[0],id="Autre",jour="Samedi")
        self.assertFalse(donnees.enregistrer_planning([*ancien,doublon],self.lundi))
        self.assertFalse(donnees.enregistrer_planning([{"id":"Incomplet"}],self.lundi))
        self.assertEqual(donnees.planning_semaine(self.lundi),ancien)

    def test_autre_ecole_memes_ids_et_sauvegarde_restituable(self):
        self.publier()
        identifiant = self.annuaire.inscrire("Autre école","Resp. école","resp@example.test","mot-de-demo")
        autre = self.annuaire.ouvrir(identifiant)
        with patch("gui.session_etablissement.espace_actif",return_value=autre):
            self.mobile("M1")
            self.assertTrue(donnees.modifier_element("materiel.json","M1",{"nom":"Valise Médecine"}))
            self.assertEqual(len(donnees.horaires()),4)
            self.assertFalse(donnees.planning_semaine(self.lundi))
        self.assertEqual(self.m.charger("materiel.json")[0]["nom"],"Valise M1")
        for espace in (self.espace,autre):
            destination = self.racine/"copies"
            archive = sauvegarder_espace(espace,destination)
            self.assertEqual(archive.parent.name,espace.identifiant)
            with ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                attendus = {p.name:p.read_bytes() for p in espace.gestion.dossier_donnees.glob("*.json")}
                self.assertEqual({n:z.read(n) for n in z.namelist()},attendus)
                restauration = self.racine/"restau"/espace.identifiant
                z.extractall(restauration)
            copie = JSONManager(str(restauration))
            for nom in attendus:
                self.assertEqual(copie.charger(nom),espace.gestion.charger(nom))

    def test_sauvegarde_invalide_ne_publie_pas_de_zip(self):
        (self.m.dossier_donnees/"materiel.json").write_text("{",encoding="utf-8")
        destination = self.racine/"copies"
        with self.assertRaises(ValueError):
            sauvegarder_espace(self.espace,destination)
        self.assertFalse(any(p.is_file() for p in destination.rglob("*")))
