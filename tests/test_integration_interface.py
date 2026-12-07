"""Régressions observées entre la GUI, le véritable JSONManager et Generator."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import date, timedelta
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from filelock import FileLock
from gui import disponibilites, donnees, generation_view, login_view
from services.json_manager import JSONManager


class TestIntegrationInterface(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        dossier = stack.enter_context(tempfile.TemporaryDirectory())
        self.manager = JSONManager(dossier)
        verrou = FileLock(str(Path(dossier) / ".interface.lock"))
        for module in (donnees, disponibilites):
            stack.enter_context(patch.object(module, "gestion", lambda: self.manager))
            stack.enter_context(patch.object(module, "verrou", lambda: verrou))
        aujourd_hui = date.today()
        self.lundi = aujourd_hui + timedelta(days=7 - aujourd_hui.weekday())
        self.groupe = {"id": "G1", "nom": "G1", "filiere_id": "F1", "effectif": 30}
        self.salles = [{"id": "S1", "nom": "Salle 1", "capacite": 30, "type": "tp", "equipements": ["vidéo"]},
                       {"id": "S2", "nom": "Salle 2", "capacite": 45, "type": "cours", "equipements": []}]
        self.affectations = [{"id": identifiant, "prof_id": "P1", "groupe_id": "G1",
                              "module_id": "M1", "type": "TP", "duree": 90} for identifiant in ("A1", "A2")]
        self.compte = {"id": "E1", "nom": "Étudiante", "email": "etudiante@example.test",
                       "password": "test-connexion", "role": "etudiant"}
        for nom, lignes in (("salles", self.salles), ("groupes", [self.groupe]),
                            ("affectations", self.affectations), ("utilisateurs", [self.compte])):
            self.assertTrue(self.manager.sauvegarder(nom + ".json", lignes))

    def test_login_et_affectation_de_groupe_sans_changer_le_schema(self):
        u = login_view.verifier_identifiants(self.compte["email"], self.compte["password"])
        self.assertEqual(u, self.compte)
        self.assertIsNone(login_view.verifier_identifiants(self.compte["email"], "incorrect"))
        self.assertTrue(donnees.modifier_element("utilisateurs.json", "E1", {"groupe_id": "G1"}))
        self.assertTrue(donnees.modifier_element("utilisateurs.json", "E1", {"nom": "Autre nom"}))
        self.assertEqual(donnees.charger_json("utilisateurs.json")[0]["groupe_id"], "G1")
        self.assertEqual(set(self.manager.charger("utilisateurs.json")[0]), set(self.compte))

    def test_rapport_contrat_affichage_et_persistance(self):
        rapport = donnees.generer_emploi_du_temps(self.lundi)
        vue = generation_view._normaliser(rapport)
        self.assertEqual([s["seance_id"] for s in vue["emploi_du_temps"]], ["A1", "A2"])
        self.assertEqual(len(vue["conflits"]), len(rapport["conflits"]))
        self.assertEqual(donnees.analyser_planning(rapport["planning"], self.lundi), [])
        self.assertTrue(donnees.enregistrer_planning(vue["planning"], self.lundi))
        relu = JSONManager(str(self.manager.dossier_donnees))
        disque = relu.rechercher_par_id("plannings_semaines.json", self.lundi.isoformat())["planning"]
        self.assertEqual(relu.charger("emplois_du_temps.json"), [])
        self.assertEqual(disque, rapport["planning"])
        self.assertEqual(set(disque[0]), {"id", "seance_id", "salle_id", "groupe_id", "jour", "creneau"})
        self.assertEqual(donnees.planning_affiche(self.lundi)[0]["heure_fin"], "10:00")
        self.assertEqual(disponibilites.salles_libres(self.lundi.isoformat(), "08:30", 30, "vidéo"), [])

    def test_indisponibilite_ciblee_et_validation_avant_sauvegarde(self):
        ancien = donnees.generer_emploi_du_temps(self.lundi)["planning"]
        self.assertTrue(donnees.enregistrer_planning(ancien, self.lundi))
        ok, message, intervention = disponibilites.creer_indisponibilite("P1", self.lundi.isoformat(), "08:30 - 10:00", "Absence")
        self.assertTrue(ok)
        self.assertFalse(intervention)
        self.assertIn("réajusté automatiquement", message)
        publie = donnees.planning_semaine(self.lundi)
        self.assertNotEqual(publie, ancien)
        self.assertEqual(publie[1], ancien[1])
        nouveaux = donnees.generer_emploi_du_temps(self.lundi)["planning"]
        self.assertEqual(len(nouveaux), 2)
        self.assertNotIn(("Lundi", "08:30-10:00"), [(s["jour"], s["creneau"]) for s in nouveaux])
        self.assertFalse(donnees.enregistrer_planning(ancien, self.lundi))
        self.assertEqual(donnees.planning_semaine(self.lundi), publie)
        self.assertEqual(self.manager.charger("emplois_du_temps.json"), [])
        semaine_suivante = self.lundi + timedelta(days=7)
        self.assertEqual(donnees.generer_emploi_du_temps(semaine_suivante)["planning"], ancien)

    def test_reservations_concurrentes_et_historique_de_refus(self):
        date_iso = self.lundi.isoformat()
        for prof in ("P1", "P2"):
            ok, _ = disponibilites.creer_reservation(prof, "S1", date_iso, "08:30 - 10:00", "Rattrapage")
            self.assertTrue(ok)
        ids = [r["id"] for r in self.manager.charger("reservations.json")]
        with ThreadPoolExecutor(max_workers=2) as executor:
            resultats = list(executor.map(lambda r: disponibilites.changer_statut_reservation(r, "validee"), ids))
        self.assertEqual(sum(ok for ok, _ in resultats), 1)
        self.assertFalse(disponibilites.salle_est_libre("S1", date_iso, "08:30"))
        refusee = ids[next(i for i, (ok, _) in enumerate(resultats) if not ok)]
        self.assertTrue(disponibilites.changer_statut_reservation(refusee, "refusee")[0])
        actives = self.manager.charger("reservations.json")
        self.assertEqual([r["statut"] for r in actives], ["validee"])
        self.assertEqual(set(actives[0]), {"id", "prof_id", "salle_id", "date", "creneau", "statut"})
        suivi = next(r for r in disponibilites.reservations_affichees() if r["id"] == refusee)
        self.assertEqual((suivi["statut"], suivi["motif"]), ("refusee", "Rattrapage"))
        planning = donnees.generer_emploi_du_temps(self.lundi)["planning"]
        self.assertFalse(any((s["salle_id"], s["jour"], s["creneau"]) ==
                             ("S1", "Lundi", "08:30-10:00") for s in planning))

    def test_prof_deja_en_cours_dans_une_autre_salle(self):
        planning = donnees.generer_emploi_du_temps(self.lundi)["planning"]
        self.assertTrue(donnees.enregistrer_planning(planning, self.lundi))
        ok, _ = disponibilites.creer_reservation("P1", "S2", self.lundi.isoformat(), "08:30 - 10:00", "Réunion")
        self.assertTrue(ok)
        reservation = self.manager.charger("reservations.json")[0]
        self.assertFalse(disponibilites.changer_statut_reservation(reservation["id"], "validee")[0])
        self.assertEqual(self.manager.charger("reservations.json")[0]["statut"], "en_attente")

    def test_seances_non_placees_et_echec_decriture(self):
        self.manager.sauvegarder("salles.json", [])
        vue = generation_view._normaliser(donnees.generer_emploi_du_temps(self.lundi))
        self.assertEqual([n["seance"]["id"] for n in vue["non_planifiees"]], ["A1", "A2"])
        ecran = SimpleNamespace(rapport={"planning": []}, reference_rapport=self.lundi, page=object(), on_voir=Mock())
        with patch.object(self.manager, "sauvegarder", return_value=False), patch.object(generation_view, "notifier") as notification:
            generation_view.PageGeneration._enregistrer_confirme(ecran)
        self.assertEqual(notification.call_args.args[-1], "erreur")
        ecran.on_voir.assert_not_called()
