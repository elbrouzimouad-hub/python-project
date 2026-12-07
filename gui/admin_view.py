# -*- coding: utf-8 -*-
"""
admin_view.py : Espace Administrateur = barre latérale + zone de contenu.
Les 6 pages CRUD utilisent toutes la même classe PageCrud (components.py) avec une configuration.
"""
from pathlib import Path

import flet as ft

from config import ROLES, TYPES_SEANCE
from gui.components import (entete, BarreLaterale, PageCrud, titre_page, carte_stat,
                            notifier, page_en_construction)
from gui.donnees import charger_json
from gui.session_etablissement import espace_actif
from services.backup import sauvegarder_espace
from gui.generation_view import PageGeneration
from gui.grille_edt import VueEmploiDuTemps, barre_export
from gui.reservations_view import ListeReservations, PageIndisponibilites
from gui.statistiques import taux_global
from gui.statistiques_view import PageStatistiques

# ---------------------------------------------------------------------
# Configuration des entités CRUD (les noms de champs doivent être identiques
# à ceux des classes du Membre 1 et des fichiers JSON du Membre 3)
# ---------------------------------------------------------------------
ENTITES = {
    "utilisateurs": {
        "titre": "Utilisateurs", "fichier": "utilisateurs.json", "prefixe_id": "USR",
        "libelle_ajout": "Ajouter un utilisateur",
        "champs": [
            {"cle": "nom", "label": "Nom complet", "type": "text"},
            {"cle": "email", "label": "Adresse e-mail", "type": "email"},
            {"cle": "password", "label": "Mot de passe", "type": "password"},
            {"cle": "role", "label": "Rôle", "type": "choix", "valeurs": list(ROLES.values())},
            {"cle": "groupe_id", "label": "Groupe (pour les étudiants)", "type": "reference",
             "fichier": "groupes.json", "affichage": "nom", "requis": False},
        ],
        "colonnes": [
            {"cle": "id", "titre": "ID", "largeur": 1},
            {"cle": "nom", "titre": "Nom", "largeur": 2},
            {"cle": "email", "titre": "E-mail", "largeur": 3},
            {"cle": "role", "titre": "Rôle", "largeur": 2},
        ],
    },
    "filieres": {
        "titre": "Filières", "fichier": "filieres.json", "prefixe_id": "FIL",
        "libelle_ajout": "Ajouter une filière",
        "champs": [
            {"cle": "code", "label": "Code (ex : LID)", "type": "text"},
            {"cle": "nom", "label": "Nom de la filière", "type": "text"},
            {"cle": "niveau", "label": "Niveau", "type": "text"},
        ],
        "colonnes": [
            {"cle": "id", "titre": "ID", "largeur": 1},
            {"cle": "code", "titre": "Code", "largeur": 1},
            {"cle": "nom", "titre": "Nom", "largeur": 4},
            {"cle": "niveau", "titre": "Niveau", "largeur": 1},
        ],
    },
    "groupes": {
        "titre": "Groupes", "fichier": "groupes.json", "prefixe_id": "GRP",
        "libelle_ajout": "Ajouter un groupe",
        "champs": [
            {"cle": "nom", "label": "Nom du groupe", "type": "text"},
            {"cle": "filiere_id", "label": "Filière", "type": "reference",
             "fichier": "filieres.json", "affichage": "nom"},
            {"cle": "effectif", "label": "Effectif", "type": "int"},
        ],
        "colonnes": [
            {"cle": "id", "titre": "ID", "largeur": 1},
            {"cle": "nom", "titre": "Groupe", "largeur": 2},
            {"cle": "filiere_id", "titre": "Filière", "largeur": 3,
             "reference": ("filieres.json", "nom")},
            {"cle": "effectif", "titre": "Effectif", "largeur": 1},
        ],
    },
    "modules": {
        "titre": "Modules", "fichier": "modules.json", "prefixe_id": "MOD",
        "libelle_ajout": "Ajouter un module",
        "champs": [
            {"cle": "code", "label": "Code (ex : PY)", "type": "text"},
            {"cle": "nom", "label": "Nom du module", "type": "text"},
            {"cle": "volume_horaire", "label": "Volume horaire (h)", "type": "int"},
            {"cle": "filiere_id", "label": "Filière", "type": "reference",
             "fichier": "filieres.json", "affichage": "nom"},
        ],
        "colonnes": [
            {"cle": "id", "titre": "ID", "largeur": 1},
            {"cle": "code", "titre": "Code", "largeur": 1},
            {"cle": "nom", "titre": "Module", "largeur": 4},
            {"cle": "volume_horaire", "titre": "Volume (h)", "largeur": 1},
            {"cle": "filiere_id", "titre": "Filière", "largeur": 3,
             "reference": ("filieres.json", "nom")},
        ],
    },
    "salles": {
        "titre": "Salles", "fichier": "salles.json", "prefixe_id": "SAL",
        "libelle_ajout": "Ajouter une salle",
        "champs": [
            {"cle": "nom", "label": "Nom de la salle", "type": "text"},
            {"cle": "capacite", "label": "Capacité (places)", "type": "int"},
            {"cle": "type", "label": "Type", "type": "choix",
             "valeurs": ["amphi", "cours", "tp"]},
            {"cle": "equipements", "label": "Équipements", "type": "liste", "requis": False},
        ],
        "colonnes": [
            {"cle": "id", "titre": "ID", "largeur": 1},
            {"cle": "nom", "titre": "Nom", "largeur": 2},
            {"cle": "capacite", "titre": "Capacité", "largeur": 1},
            {"cle": "type", "titre": "Type", "largeur": 2},
            {"cle": "equipements", "titre": "Équipements", "largeur": 3},
        ],
    },
    "materiel": {
        "titre": "Matériel mobile", "fichier": "materiel.json", "prefixe_id": "MAT",
        "libelle_ajout": "Ajouter un équipement mobile",
        "champs": [
            {"cle": "nom", "label": "Nom de l’exemplaire", "type": "text"},
            {"cle": "type", "label": "Type d’équipement (ex. projecteur)", "type": "text"},
        ],
        "colonnes": [
            {"cle": "id", "titre": "ID", "largeur": 1},
            {"cle": "nom", "titre": "Exemplaire", "largeur": 3},
            {"cle": "type", "titre": "Type d’équipement", "largeur": 2},
        ],
    },
    # Une affectation = « tel enseignant enseigne tel module à tel groupe » : c'est ce que lit le générateur
    "affectations": {
        "titre": "Affectations", "fichier": "affectations.json", "prefixe_id": "AFF",
        "libelle_ajout": "Ajouter une affectation",
        "champs": [
            {"cle": "module_id", "label": "Module", "type": "reference",
             "fichier": "modules.json", "affichage": "{code} — {nom}"},
            {"cle": "prof_id", "label": "Enseignant", "type": "reference",
             "fichier": "utilisateurs.json", "affichage": "nom",
             "filtre": {"role": ROLES["ENSEIGNANT"]}},
            {"cle": "groupe_id", "label": "Groupe", "type": "reference",
             "fichier": "groupes.json", "affichage": "nom"},
            {"cle": "type", "label": "Type de séance", "type": "choix", "valeurs": TYPES_SEANCE},
            {"cle": "duree", "label": "Durée (minutes)", "type": "int", "fixe": 90},
            {"cle": "equipements_requis", "label": "Équipements requis (types)", "type": "liste", "requis": False},
        ],
        "colonnes": [
            {"cle": "id", "titre": "ID", "largeur": 1},
            {"cle": "module_id", "titre": "Module", "largeur": 4,
             "reference": ("modules.json", "{code} — {nom}")},
            {"cle": "prof_id", "titre": "Enseignant", "largeur": 3,
             "reference": ("utilisateurs.json", "nom")},
            {"cle": "groupe_id", "titre": "Groupe", "largeur": 2,
             "reference": ("groupes.json", "nom")},
            {"cle": "type", "titre": "Type", "largeur": 1},
            {"cle": "duree", "titre": "Durée (min)", "largeur": 1},
        ],
    },
}

# Menu de gauche : (titre de section, [(clé, libellé, icône), ...])
SECTIONS = [
    ("", [("tableau_de_bord", "Tableau de bord", ft.Icons.DASHBOARD_OUTLINED)]),
    ("DONNÉES", [
        ("utilisateurs", "Utilisateurs", ft.Icons.PEOPLE_OUTLINE),
        ("filieres", "Filières", ft.Icons.SCHOOL_OUTLINED),
        ("groupes", "Groupes", ft.Icons.GROUPS_OUTLINED),
        ("modules", "Modules", ft.Icons.MENU_BOOK_OUTLINED),
        ("salles", "Salles", ft.Icons.MEETING_ROOM_OUTLINED),
        ("materiel", "Matériel mobile", ft.Icons.INVENTORY_2_OUTLINED),
    ]),
    ("PLANIFICATION", [
        ("affectations", "Affectations", ft.Icons.ASSIGNMENT_OUTLINED),
        ("generation", "Génération automatique", ft.Icons.AUTO_AWESOME),
        ("emplois_du_temps", "Emplois du temps", ft.Icons.CALENDAR_MONTH_OUTLINED),
    ]),
    ("DEMANDES ET CONTRAINTES", [
        ("reservations", "Réservations", ft.Icons.EVENT_AVAILABLE_OUTLINED),
        ("disponibilites", "Disponibilités enseignants", ft.Icons.EVENT_BUSY_OUTLINED),
    ]),
    ("ANALYSE", [
        ("statistiques", "Statistiques", ft.Icons.BAR_CHART),
    ]),
]
# dictionnaire clé -> (libellé, icône), utilisé pour les pages provisoires
LIBELLES = {cle: (libelle, icone) for _, elements in SECTIONS for cle, libelle, icone in elements}


class AdminView:
    def __init__(self, page, utilisateur, on_logout):
        self.page = page
        self.utilisateur = utilisateur
        self.semaine_affichee = None
        self.on_logout = on_logout
        self.zone = ft.Container(expand=True, padding=28)       # zone de droite qui change
        self.barre = BarreLaterale(SECTIONS, self.afficher_page, "tableau_de_bord")

    # ---------- navigation interne ----------
    def afficher_page(self, cle):
        """Appelée par la barre latérale : remplace le contenu de la zone de droite."""
        self.zone.content = self._creer_page(cle)
        self.zone.update()

    def _creer_page(self, cle):
        if cle == "tableau_de_bord":
            return self._tableau_de_bord()
        if cle in ENTITES:
            return PageCrud(self.page, **ENTITES[cle]).construire()
        if cle == "reservations":
            return ft.Column(expand=True, spacing=18, controls=[
                titre_page("Réservations", "Acceptez ou refusez les demandes de salles des enseignants"),
                ListeReservations(self.page, mode="admin").construire(),
            ])
        if cle == "disponibilites":
            return PageIndisponibilites(self.page).construire()
        if cle == "generation":
            return PageGeneration(
                self.page,
                on_voir_emploi_du_temps=self._voir_semaine,
            ).construire()
        if cle == "emplois_du_temps":
            vue = VueEmploiDuTemps(self.page, reference=self.semaine_affichee)
            return ft.Column(expand=True, spacing=8, controls=[
                titre_page("Emplois du temps",
                           "Consultez l'emploi du temps par groupe, par enseignant ou par salle",
                           action=barre_export(self.page, vue)),
                vue.construire(),
            ])
        if cle == "statistiques":
            return PageStatistiques().construire()
        libelle, icone = LIBELLES[cle]
        return page_en_construction(libelle, icone)

    def _voir_semaine(self, reference):
        self.semaine_affichee = reference
        self.barre.selectionner("emplois_du_temps")

    def _sauvegarder(self, e):
        destination = Path(__file__).resolve().parents[1] / "sauvegardes"
        try:
            archive = sauvegarder_espace(espace_actif(), destination)
        except (OSError, ValueError, TypeError) as erreur:
            notifier(self.page, f"Sauvegarde impossible : {erreur}", "erreur")
            return
        notifier(self.page, f"Sauvegarde créée dans {archive}", "succes")

    # ---------- tableau de bord ----------
    def _tableau_de_bord(self):
        utilisateurs = charger_json("utilisateurs.json")
        reservations = charger_json("reservations.json")
        stats = [
            ("Salles", len(charger_json("salles.json")), ft.Icons.MEETING_ROOM_OUTLINED),
            ("Enseignants", sum(u["role"] == ROLES["ENSEIGNANT"] for u in utilisateurs),
             ft.Icons.PERSON_OUTLINE),
            ("Étudiants", sum(u["role"] == ROLES["ETUDIANT"] for u in utilisateurs),
             ft.Icons.SCHOOL_OUTLINED),
            ("Filières", len(charger_json("filieres.json")), ft.Icons.ACCOUNT_TREE_OUTLINED),
            ("Groupes", len(charger_json("groupes.json")), ft.Icons.GROUPS_OUTLINED),
            ("Modules", len(charger_json("modules.json")), ft.Icons.MENU_BOOK_OUTLINED),
            ("Séances planifiées", len(charger_json("emplois_du_temps.json")),
             ft.Icons.EVENT_NOTE_OUTLINED),
            ("Taux d'occupation", f"{taux_global() * 100:.0f} %", ft.Icons.INSIGHTS),
            ("Réservations en attente",
             sum(r.get("statut") == "en_attente" for r in reservations),
             ft.Icons.PENDING_ACTIONS_OUTLINED),
        ]
        cartes = ft.Row(wrap=True, spacing=16, run_spacing=16,
                        controls=[carte_stat(t, v, i) for t, v, i in stats])
        actions = ft.Row(wrap=True, spacing=12, controls=[
            ft.OutlinedButton("Sauvegarder les données", icon=ft.Icons.SAVE_OUTLINED, height=46,
                              on_click=self._sauvegarder),
            ft.Button("Générer l'emploi du temps", icon=ft.Icons.AUTO_AWESOME, height=46,
                      bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                      on_click=lambda e: self.barre.selectionner("generation")),
            ft.OutlinedButton("Voir les réservations", icon=ft.Icons.EVENT_AVAILABLE_OUTLINED,
                              height=46,
                              on_click=lambda e: self.barre.selectionner("reservations")),
        ])
        return ft.Column(
            expand=True, spacing=24, scroll=ft.ScrollMode.AUTO,
            controls=[
                titre_page(f"Bonjour {self.utilisateur['nom']}",
                           "Vue d'ensemble de votre établissement"),
                cartes,
                ft.Text("Actions rapides", size=18, weight=ft.FontWeight.BOLD),
                actions,
            ],
        )

    def construire(self):
        self.zone.content = self._creer_page("tableau_de_bord")
        return ft.Column(
            expand=True, spacing=0,
            controls=[
                entete(self.page, "Espace Administrateur", self.utilisateur, self.on_logout),
                ft.Row(expand=True, spacing=0,
                       controls=[self.barre.construire(), self.zone]),
            ],
        )