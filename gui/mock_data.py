# -*- coding: utf-8 -*-
"""
Données de test TEMPORAIRES, utilisées tant que services/json_manager.py (Membre 3) n'est pas prêt.
Les noms des fonctions sont identiques à ceux de la fiche du Membre 3 : on pourra donc les remplacer
sans rien changer dans les vues (voir gui/donnees.py).
"""
import copy

_DONNEES = {
    "utilisateurs.json": [
        {"id": "U001", "nom": "Admin", "prenom": "Système", "email": "admin@fstt.ma",
         "mot_de_passe": "admin", "role": "admin"},
        {"id": "U002", "nom": "Alami", "prenom": "Karim", "email": "prof@fstt.ma",
         "mot_de_passe": "prof", "role": "enseignant"},
        {"id": "U003", "nom": "Bennani", "prenom": "Sara", "email": "etudiant@fstt.ma",
         "mot_de_passe": "etudiant", "role": "etudiant", "groupe_id": "G001"},
        {"id": "U004", "nom": "Idrissi", "prenom": "Nadia", "email": "n.idrissi@fstt.ma",
         "mot_de_passe": "1234", "role": "enseignant"},
        {"id": "U005", "nom": "Tazi", "prenom": "Omar", "email": "o.tazi@fstt.ma",
         "mot_de_passe": "1234", "role": "etudiant", "groupe_id": "G003"},
    ],
    "filieres.json": [
        {"id": "F001", "code": "LID", "nom": "Licence Ingénierie des Données"},
        {"id": "F002", "code": "LG", "nom": "Licence Génie Informatique"},
        {"id": "F003", "code": "LEEA", "nom": "Licence Électronique et Automatique"},
    ],
    "groupes.json": [
        {"id": "G001", "nom": "LID-G1", "filiere_id": "F001", "effectif": 32},
        {"id": "G002", "nom": "LID-G2", "filiere_id": "F001", "effectif": 30},
        {"id": "G003", "nom": "LG-G1", "filiere_id": "F002", "effectif": 35},
    ],
    "modules.json": [
        {"id": "M001", "code": "PY", "nom": "Python pour la science des données", "filiere_id": "F001"},
        {"id": "M002", "code": "BD", "nom": "Bases de données", "filiere_id": "F001"},
        {"id": "M003", "code": "ALGO", "nom": "Algorithmique", "filiere_id": "F002"},
        {"id": "M004", "code": "RES", "nom": "Réseaux", "filiere_id": "F002"},
    ],
    "salles.json": [
        {"id": "S001", "nom": "Amphi A", "capacite": 200, "type": "Amphithéâtre",
         "equipements": ["Vidéoprojecteur", "Micro"]},
        {"id": "S002", "nom": "Salle TD 1", "capacite": 40, "type": "Salle TD",
         "equipements": ["Tableau"]},
        {"id": "S003", "nom": "Salle TP Info 1", "capacite": 30, "type": "Salle TP",
         "equipements": ["Ordinateurs", "Vidéoprojecteur"]},
    ],
        "affectations.json": [
        {"id": "A001", "module_id": "M001", "enseignant_id": "U002", "groupe_id": "G001", "type": "TP", "nb_seances": 1},
        {"id": "A002", "module_id": "M001", "enseignant_id": "U002", "groupe_id": "G002", "type": "TP", "nb_seances": 1},
        {"id": "A003", "module_id": "M002", "enseignant_id": "U004", "groupe_id": "G001", "type": "CM", "nb_seances": 1},
        {"id": "A004", "module_id": "M002", "enseignant_id": "U004", "groupe_id": "G001", "type": "TD", "nb_seances": 2},
        {"id": "A005", "module_id": "M003", "enseignant_id": "U004", "groupe_id": "G003", "type": "CM", "nb_seances": 1},
        {"id": "A006", "module_id": "M004", "enseignant_id": "U002", "groupe_id": "G003", "type": "TD", "nb_seances": 1},
        # A007 : impossible volontairement (35 étudiants, mais la plus grande salle TP a 30 places)
        {"id": "A007", "module_id": "M003", "enseignant_id": "U004", "groupe_id": "G003", "type": "TP", "nb_seances": 1},
    ],
        "emplois_du_temps.json": [
        {"id": "E001", "module_id": "M001", "enseignant_id": "U002", "groupe_id": "G001",
         "salle_id": "S003", "jour": "Lundi", "heure_debut": "08:30", "heure_fin": "10:30", "type": "TP"},
        {"id": "E002", "module_id": "M002", "enseignant_id": "U004", "groupe_id": "G001",
         "salle_id": "S002", "jour": "Lundi", "heure_debut": "10:45", "heure_fin": "12:45", "type": "TD"},
        {"id": "E003", "module_id": "M001", "enseignant_id": "U002", "groupe_id": "G002",
         "salle_id": "S003", "jour": "Mardi", "heure_debut": "08:30", "heure_fin": "10:30", "type": "TP"},
        {"id": "E004", "module_id": "M003", "enseignant_id": "U004", "groupe_id": "G003",
         "salle_id": "S001", "jour": "Mercredi", "heure_debut": "14:30", "heure_fin": "16:30", "type": "CM"},
        {"id": "E005", "module_id": "M002", "enseignant_id": "U004", "groupe_id": "G001",
         "salle_id": "S001", "jour": "Jeudi", "heure_debut": "08:30", "heure_fin": "10:30", "type": "CM"},
        {"id": "E006", "module_id": "M004", "enseignant_id": "U002", "groupe_id": "G003",
         "salle_id": "S002", "jour": "Jeudi", "heure_debut": "16:45", "heure_fin": "18:45", "type": "TD"},
        # E007 : conflit VOLONTAIRE (même enseignant et même salle que E006) pour tester l'affichage
        {"id": "E007", "module_id": "M004", "enseignant_id": "U002", "groupe_id": "G002",
         "salle_id": "S002", "jour": "Jeudi", "heure_debut": "16:45", "heure_fin": "18:45", "type": "TD"},
    ],
            "reservations.json": [
        {"id": "R001", "enseignant_id": "U002", "salle_id": "S002", "date": "2026-12-03",
         "heure_debut": "14:30", "heure_fin": "16:30", "motif": "Séance de rattrapage",
         "statut": "en_attente"},
        {"id": "R002", "enseignant_id": "U004", "salle_id": "S001", "date": "2026-12-04",
         "heure_debut": "10:45", "heure_fin": "12:45", "motif": "Conférence invitée",
         "statut": "acceptee"},
        {"id": "R003", "enseignant_id": "U002", "salle_id": "S003", "date": "2026-12-07",
         "heure_debut": "08:30", "heure_fin": "10:30", "motif": "TP supplémentaire",
         "statut": "refusee"},
    ],
    "indisponibilites.json": [],
}


def charger_json(nom_fichier):
    """Retourne la liste des éléments du fichier (une copie, pour ne rien modifier par erreur)."""
    return copy.deepcopy(_DONNEES.get(nom_fichier, []))


def sauvegarder_json(nom_fichier, donnees):
    _DONNEES[nom_fichier] = copy.deepcopy(donnees)


def ajouter_element(nom_fichier, nouvel_element):
    _DONNEES.setdefault(nom_fichier, []).append(copy.deepcopy(nouvel_element))


def modifier_element(nom_fichier, id, nouvel_element):
    for i, element in enumerate(_DONNEES.get(nom_fichier, [])):
        if element["id"] == id:
            _DONNEES[nom_fichier][i] = copy.deepcopy(nouvel_element)
            return True
    return False


def supprimer_element(nom_fichier, id):
    avant = len(_DONNEES.get(nom_fichier, []))
    _DONNEES[nom_fichier] = [e for e in _DONNEES.get(nom_fichier, []) if e["id"] != id]
    return len(_DONNEES[nom_fichier]) < avant


def rechercher_par_id(nom_fichier, id):
    for element in _DONNEES.get(nom_fichier, []):
        if element["id"] == id:
            return copy.deepcopy(element)
    return None