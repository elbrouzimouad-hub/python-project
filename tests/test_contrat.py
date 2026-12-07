import tempfile
import unittest
from services.json_manager import JSONManager

SCHEMAS = {
 'utilisateurs': 'id nom email password role',
 'filieres': 'id code nom niveau',
 'groupes': 'id nom filiere_id effectif',
 'modules': 'id code nom filiere_id volume_horaire',
 'salles': 'id nom capacite type equipements',
 'affectations': 'id module_id prof_id groupe_id type duree',
 'emplois_du_temps': 'id groupe_id seance_id salle_id jour creneau',
 'reservations': 'id prof_id salle_id date creneau statut',
}

class TestContrat(unittest.TestCase):
    def test_crud_public(self):
        with tempfile.TemporaryDirectory() as dossier:
            m = JSONManager(dossier)
            f = 'test.json'
            self.assertEqual(m.charger(f), [])
            self.assertTrue(m.sauvegarder(f, []))
            self.assertTrue(m.ajouter(f, {'id':'X1','nom':'Avant'}))
            self.assertTrue(m.modifier(f,'X1',{'nom':'Après'}))
            self.assertEqual(m.rechercher_par_id(f,'X1')['nom'],'Après')
            self.assertTrue(m.supprimer(f,'X1'))
            self.assertIsNone(m.rechercher_par_id(f,'X1'))
            self.assertFalse(m.supprimer(f,'X1'))
            self.assertFalse(m.modifier(f,'X1',{}))
    def test_donnees_initiales(self):
        m = JSONManager()
        d = {k:m.charger(k+'.json') for k in SCHEMAS}
        for k, champs in SCHEMAS.items():
            self.assertTrue(d[k], k)
            for x in d[k]: self.assertEqual(set(x),set(champs.split()),k)
        ids = {k:{x['id'] for x in v} for k,v in d.items()}
        profs = {x['id'] for x in d['utilisateurs'] if x['role']=='prof'}
        for x in d['utilisateurs']: self.assertIn(x['role'], ['admin','prof','etudiant'])
        for x in d['salles']: self.assertIn(x['type'], ['cours','tp','amphi'])
        for k in ['groupes','modules']:
            for x in d[k]: self.assertIn(x['filiere_id'],ids['filieres'])
        for x in d['affectations']:
            self.assertIn(x['prof_id'],profs)
            self.assertIn(x['module_id'],ids['modules'])
            self.assertIn(x['groupe_id'],ids['groupes'])
        from services.calendrier import lire_creneaux
        creneaux = lire_creneaux(m)
        for x in d['emplois_du_temps']:
            self.assertIn(x['groupe_id'],ids['groupes'])
            self.assertIn(x['seance_id'],ids['affectations'])
            self.assertIn(x['salle_id'],ids['salles'])
            self.assertIn(x['jour'],['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi'])
            self.assertIn(x['creneau'],creneaux)
            self.assertEqual(m.rechercher_par_id('affectations.json',x['seance_id'])['groupe_id'],x['groupe_id'])
            self.assertGreaterEqual(m.rechercher_par_id('salles.json',x['salle_id'])['capacite'],m.rechercher_par_id('groupes.json',x['groupe_id'])['effectif'])
        for x in d['reservations']:
            self.assertIn(x['prof_id'],profs)
            self.assertIn(x['salle_id'],ids['salles'])
            self.assertIn(x['statut'],['en_attente','validee'])
            self.assertIn(x['creneau'],creneaux)
