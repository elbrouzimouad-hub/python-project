# -*- coding: utf-8 -*-
"""
enseignant_view.py : Espace Enseignant = barre latérale + zone de contenu.
Pages : emploi du temps personnel, recherche de salle, mes réservations, mes indisponibilités.
"""
import flet as ft

from gui.components import entete, BarreLaterale, titre_page, notifier
from gui.grille_edt import VueEmploiDuTemps, barre_export
from gui.salles_libres import RechercheSalles
from gui.reservations_view import (ListeReservations, PageIndisponibilites,
                                   ouvrir_formulaire_reservation)

SECTIONS = [
    ("", [
        ("emploi_du_temps", "Mon emploi du temps", ft.Icons.CALENDAR_MONTH_OUTLINED),
        ("salles", "Rechercher une salle", ft.Icons.SEARCH),
    ]),
    ("DEMANDES", [
        ("reservations", "Mes réservations", ft.Icons.EVENT_AVAILABLE_OUTLINED),
        ("indisponibilites", "Mes indisponibilités", ft.Icons.EVENT_BUSY_OUTLINED),
    ]),
]


class EnseignantView:
    def __init__(self, page, utilisateur, on_logout):
        self.page = page
        self.utilisateur = utilisateur
        self.on_logout = on_logout
        self.zone = ft.Container(expand=True, padding=28)
        self.barre = BarreLaterale(SECTIONS, self.afficher_page, "emploi_du_temps")

    def afficher_page(self, cle):
        self.zone.content = self._creer_page(cle)
        self.zone.update()

    def _creer_page(self, cle):
        if cle == "emploi_du_temps":
            vue = VueEmploiDuTemps(self.page, fixe=("enseignant", self.utilisateur["id"]))
            return ft.Column(expand=True, spacing=8, controls=[
                titre_page("Mon emploi du temps", self.utilisateur["nom"],
                           action=barre_export(self.page, vue)),
                vue.construire(),
            ])
        if cle == "salles":
            return ft.Column(expand=True, spacing=18, controls=[
                titre_page("Rechercher une salle libre",
                           "Filtrez par date, créneau, capacité et équipement, puis réservez"),
                RechercheSalles(self.page, on_reserver=self._reserver).construire(),
            ])
        if cle == "reservations":
            liste = ListeReservations(self.page, mode="enseignant", utilisateur=self.utilisateur)
            bouton = ft.Button("Nouvelle demande", icon=ft.Icons.ADD, height=44,
                               bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                               on_click=lambda e: ouvrir_formulaire_reservation(
                                   self.page, self.utilisateur, on_done=liste.rafraichir))
            return ft.Column(expand=True, spacing=18, controls=[
                titre_page("Mes réservations", "Suivez l'état de vos demandes de salle", action=bouton),
                liste.construire(),
            ])
        if cle == "indisponibilites":
            return PageIndisponibilites(self.page, self.utilisateur).construire()

    def _reserver(self, valeurs):
        """Depuis la recherche : formulaire prérempli, puis on affiche « Mes réservations »."""
        ouvrir_formulaire_reservation(self.page, self.utilisateur, valeurs=valeurs,
                                      on_done=lambda: self.barre.selectionner("reservations"))

    def construire(self):
        self.zone.content = self._creer_page("emploi_du_temps")
        return ft.Column(
            expand=True, spacing=0,
            controls=[
                entete(self.page, "Espace Enseignant", self.utilisateur, self.on_logout),
                ft.Row(expand=True, spacing=0, controls=[self.barre.construire(), self.zone]),
            ],
        )