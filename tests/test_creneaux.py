from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from gui import disponibilites
from gui.donnees import moteur_semaine
from services.calendrier import lire_creneaux
from services.json_manager import JSONManager


class CalendrierTest(unittest.TestCase):
    def test_calendrier_local_et_dernier_creneau(self):
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            fst, autre = JSONManager(a), JSONManager(b)
            plages = ["09:00-10:30", "10:45-12:15", "12:30-14:00", "14:15-15:45", "16:00-17:30"]
            fst.sauvegarder("creneaux.json", [{"id": p} for p in plages])
            fst.sauvegarder("groupes.json", [{"id": "G", "effectif": 20}])
            with patch("gui.donnees.gestion", return_value=fst):
                self.assertEqual(len(disponibilites.libelles_creneaux()), 5)
                moteur = moteur_semaine()
            with patch("gui.donnees.gestion", return_value=autre):
                self.assertEqual(len(disponibilites.libelles_creneaux()), 4)
            moteur.indisponibilites.update(("P", "Lundi", c) for c in plages[:4])
            salle = dict(id="S", nom="Salle", type="cours", capacite=30, equipements=[])
            affectation = dict(id="A", groupe_id="G", prof_id="P")
            resultat = moteur.generer([affectation], [salle])
            self.assertEqual(resultat["planning"][0]["creneau"], plages[4])
            self.assertEqual(lire_creneaux(JSONManager(a)), tuple(plages))
