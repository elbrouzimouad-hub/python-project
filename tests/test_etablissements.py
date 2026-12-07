from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from gui import donnees
from gui.login_view import verifier_identifiants
from services.etablissements import Annuaire, FICHIERS


class TestEtablissements(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.annuaire = Annuaire(tmp.name)

    def creer(self, nom="École exemple"):
        return self.annuaire.inscrire(nom, "Responsable", "admin@example.test", "secret-test")

    def test_inscription_et_reouverture(self):
        identifiant = self.creer()
        espace = Annuaire(self.annuaire.racine).ouvrir(identifiant)
        comptes = espace.gestion.charger("utilisateurs.json")
        self.assertEqual(verifier_identifiants("admin@example.test", "secret-test", comptes)["role"], "admin")
        self.assertIsNone(verifier_identifiants("admin@example.test", "incorrect", comptes))
        for nom in FICHIERS:
            self.assertTrue((espace.gestion.dossier_donnees / (nom + ".json")).is_file())
            if nom != "utilisateurs":
                self.assertEqual(espace.gestion.charger(nom + ".json"), [])

    def test_creation_simultanee(self):
        def tentative(_):
            try:
                self.creer()
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(tentative, range(2))), 1)

    def test_isolation_identifiants_identiques(self):
        a = self.annuaire.ouvrir(self.creer("École A"))
        b = self.annuaire.ouvrir(self.creer("École B"))
        for espace, nom in [(a, "Salle Informatique"), (b, "Salle Anatomie")]:
            with patch("gui.session_etablissement.espace_actif", return_value=espace):
                self.assertTrue(donnees.ajouter_element("salles.json", {"id": "SAL001", "nom": nom}))
                self.assertEqual(donnees.charger_json("salles.json")[0]["nom"], nom)
        self.assertEqual(a.gestion.charger("salles.json")[0]["nom"], "Salle Informatique")

    def test_echec_creation_ne_publie_pas(self):
        with patch("services.json_manager.JSONManager.sauvegarder", return_value=False):
            with self.assertRaises(OSError):
                self.creer()
        self.assertEqual([e["id"] for e in self.annuaire.liste()], ["fstt"])
        self.assertFalse(list(Path(self.annuaire.campus).glob("etab-*")))
