import json
import tempfile
import unittest
from pathlib import Path

from services.json_manager import JSONManager


class TestJSONManager(unittest.TestCase):
    def setUp(self):
        self.temporaire = tempfile.TemporaryDirectory()
        self.manager = JSONManager(self.temporaire.name)

    def tearDown(self):
        self.temporaire.cleanup()

    def test_charger_fichier_absent(self):
        self.assertEqual(self.manager.charger_json("test.json"), [])

    def test_sauvegarder_et_charger(self):
        donnees = [{"id": "A1", "nom": "Économie"}]
        self.assertTrue(self.manager.sauvegarder_json("test.json", donnees))
        self.assertEqual(self.manager.charger_json("test.json"), donnees)

    def test_ajouter_et_doublon(self):
        self.assertTrue(self.manager.ajouter_element("test.json", {"id": "A1", "nom": "Test"}))
        with self.assertRaises(ValueError):
            self.manager.ajouter_element("test.json", {"id": "A1", "nom": "Doublon"})

    def test_modifier(self):
        self.manager.sauvegarder_json("test.json", [{"id": "A1", "nom": "Ancien"}])
        self.assertTrue(self.manager.modifier_element("test.json", "A1", {"nom": "Nouveau"}))
        self.assertEqual(self.manager.rechercher_par_id("test.json", "A1")["nom"], "Nouveau")

    def test_refuser_changement_id(self):
        self.manager.sauvegarder_json("test.json", [{"id": "A1", "nom": "Test"}])
        with self.assertRaises(ValueError):
            self.manager.modifier_element("test.json", "A1", {"id": "A2"})

    def test_supprimer(self):
        self.manager.sauvegarder_json("test.json", [{"id": "A1"}])
        self.assertTrue(self.manager.supprimer_element("test.json", "A1"))
        self.assertEqual(self.manager.charger_json("test.json"), [])

    def test_refuser_ids_dupliques_a_la_sauvegarde(self):
        self.assertFalse(self.manager.sauvegarder_json("test.json", [{"id": "A1"}, {"id": "A1"}]))

    def test_refuser_chemin_non_autorise(self):
        with self.assertRaises(ValueError):
            self.manager.charger_json("../secret.json")

    def test_refuser_json_mal_forme(self):
        (self.manager.dossier_donnees / "test.json").write_text("{oops", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.manager.charger_json("test.json")


if __name__ == "__main__":
    unittest.main()
