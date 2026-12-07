# -*- coding: utf-8 -*-
"""
login_view.py : écran de connexion. Appelle on_success(utilisateur) quand les identifiants sont bons.
"""
import flet as ft

from config import ETABLISSEMENT
from gui import theme
from gui.components import logo_etablissement, bouton_theme

from gui.donnees import charger_json
from services.etablissements import Annuaire, mot_correct


def verifier_identifiants(email, mot_de_passe, comptes=None):
    """Retourne le dictionnaire de l'utilisateur si email + mot de passe sont corrects, sinon None."""
    if comptes is None:
        comptes = charger_json("utilisateurs.json")
    for utilisateur in comptes:
        if utilisateur["email"].lower() == email.strip().lower() \
                and mot_correct(mot_de_passe, utilisateur["password"]):
            return utilisateur
    return None


class LoginView:
    def __init__(self, page, on_success):
        self.page = page
        self.on_success = on_success
        self.annuaire = Annuaire()
        self.choix = ft.Dropdown(label="Établissement", value="fstt", expand=True)
        self._actualiser_etablissements()

        # Les champs sont gardés dans self pour être lus depuis se_connecter()
        self.champ_email = ft.TextField(
            label="Adresse e-mail", prefix_icon=ft.Icons.EMAIL_OUTLINED,
            border_radius=theme.RAYON, autofocus=True, on_submit=self.se_connecter,
        )
        self.champ_mdp = ft.TextField(
            label="Mot de passe", prefix_icon=ft.Icons.LOCK_OUTLINE,
            password=True, can_reveal_password=True,
            border_radius=theme.RAYON, on_submit=self.se_connecter,   # Entrée = connexion
        )
        self.message_erreur = ft.Text("", color=ft.Colors.ERROR, size=13)

    def se_connecter(self, e=None):
        # 1) validation simple des champs vides
        self.champ_email.error = None
        self.champ_mdp.error = None
        if not self.champ_email.value:
            self.champ_email.error = "Champ obligatoire"
        if not self.champ_mdp.value:
            self.champ_mdp.error = "Champ obligatoire"
        if self.champ_email.error or self.champ_mdp.error:
            self.page.update()
            return

        # 2) vérification des identifiants
        espace = self.annuaire.ouvrir(self.choix.value)
        with espace.verrou:
            comptes = espace.gestion.charger("utilisateurs.json")
            utilisateur = verifier_identifiants(self.champ_email.value, self.champ_mdp.value, comptes)
            if utilisateur and utilisateur["role"] == "etudiant":
                lien = espace.gestion.rechercher_par_id("groupes_etudiants.json", utilisateur["id"])
                if lien:
                    utilisateur["groupe_id"] = lien["groupe_id"]
        if utilisateur is None:
            self.message_erreur.color = ft.Colors.ERROR
            self.message_erreur.value = "Email ou mot de passe incorrect"
            self.page.update()
            return

        # 3) succès : on prévient main.py qui choisit l'écran selon le rôle
        self.page.session.store.set("etablissement", espace)
        self.on_success(utilisateur)

    def _actualiser_etablissements(self):
        self.choix.options = [ft.DropdownOption(key=e["id"], text=e["nom"])
                              for e in self.annuaire.liste()]

    def inscrire(self, e):
        nom = ft.TextField(label="Nom de l’établissement")
        responsable = ft.TextField(label="Nom du responsable")
        email = ft.TextField(label="E-mail administrateur")
        mot = ft.TextField(label="Mot de passe administrateur", password=True, can_reveal_password=True)
        confirmation = ft.TextField(label="Confirmer le mot de passe", password=True)
        erreur = ft.Text(color=ft.Colors.ERROR)

        def enregistrer(e):
            try:
                if mot.value != confirmation.value:
                    raise ValueError("Les mots de passe sont différents.")
                identifiant = self.annuaire.inscrire(nom.value or "", responsable.value or "",
                                                     email.value or "", mot.value or "")
            except (ValueError, OSError) as exc:
                erreur.value = str(exc)
                self.page.update()
                return
            self.page.pop_dialog()
            self._actualiser_etablissements()
            self.choix.value = identifiant
            self.champ_email.value = email.value.strip()
            self.champ_mdp.value = ""
            self.message_erreur.color = ft.Colors.PRIMARY
            self.message_erreur.value = "Établissement créé. Connectez-vous avec le compte administrateur."
            self.page.update()

        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text("Inscrire mon établissement"),
            content=ft.Column(width=420, tight=True, spacing=10, scroll=ft.ScrollMode.AUTO,
                              controls=[nom, responsable, email, mot, confirmation, erreur]),
            actions=[ft.TextButton("Annuler", on_click=lambda e: self.page.pop_dialog()),
                     ft.Button("Créer l’établissement", on_click=enregistrer)]))

    def _panneau_gauche(self):
        """Bandeau bordeaux avec logo, nom de l'établissement et slogan."""
        return ft.Container(
            expand=5, padding=48,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                colors=[theme.BORDEAUX, theme.VIN],
            ),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.START, spacing=18,
                controls=[
                    logo_etablissement(90),
                    ft.Text("Emplois du temps", size=52, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    ft.Text("Universités, écoles et instituts", size=18, color="#F2F2F2"),
                    ft.Divider(color="#55FFFFFF", height=30),
                    ft.Text(ETABLISSEMENT["slogan"], size=15, color="#F2F2F2"),
                ],
            ),
        )

    def _panneau_droit(self):
        """Formulaire de connexion centré, avec le bouton de thème en haut à droite."""
        formulaire = ft.Column(
            width=380, tight=True, spacing=16,
            controls=[
                ft.Text("Connexion", size=30, weight=ft.FontWeight.BOLD),
                ft.Text("Accédez à votre espace personnel", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(height=8),
                ft.Row([self.choix]),
                self.champ_email,
                self.champ_mdp,
                self.message_erreur,
                ft.Button("Se connecter", height=48, width=380,
                          bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                          on_click=self.se_connecter),
                ft.TextButton("Inscrire mon établissement", on_click=self.inscrire),
            ],
        )
        return ft.Container(
            expand=4, padding=20,
            content=ft.Column(
                controls=[
                    ft.Row([bouton_theme(self.page)], alignment=ft.MainAxisAlignment.END),
                    ft.Container(content=formulaire, alignment=ft.Alignment.CENTER, expand=True),
                ],
            ),
        )

    def construire(self):
        """Assemble l'écran : panneau gauche + panneau droit côte à côte."""
        return ft.Row(
            expand=True, spacing=0,
            controls=[self._panneau_gauche(), self._panneau_droit()],
        )