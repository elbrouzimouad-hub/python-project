# -*- coding: utf-8 -*-
"""
etudiant_view.py : Espace Étudiant (lecture seule) = barre latérale + zone de contenu.
Pages : emploi du temps de son groupe, recherche de salle libre.
"""
import asyncio
import flet as ft

from gui.components import entete, BarreLaterale, titre_page, page_en_construction
from gui.donnees import charger_json
from gui.grille_edt import VueEmploiDuTemps, barre_export
from gui.salles_libres import RechercheSalles

SECTIONS = [
    ("", [
        ("emploi_du_temps", "Mon emploi du temps", ft.Icons.CALENDAR_MONTH_OUTLINED),
        ("salles", "Salles libres", ft.Icons.SEARCH),
    ]),
]


class EtudiantView:
    def __init__(self, page, utilisateur, on_logout):
        self.page = page
        self.utilisateur = utilisateur
        self.on_logout = on_logout
        self.vue_edt = None
        self.cle_active = "emploi_du_temps"
        self.zone = ft.Container(expand=True, padding=28)
        self.barre = BarreLaterale(SECTIONS, self.afficher_page, "emploi_du_temps")

    def afficher_page(self, cle):
        self.cle_active = cle
        self.vue_edt = None
        self.zone.content = self._creer_page(cle)
        self.zone.update()

    def _creer_page(self, cle):
        if cle == "emploi_du_temps":
            return self._page_emploi_du_temps()
        return ft.Column(expand=True, spacing=18, controls=[
            titre_page("Salles libres",
                       "Trouvez une salle pour vos travaux de groupe ou vos révisions"),
            RechercheSalles(self.page).construire(),
        ])

    def _page_emploi_du_temps(self):
        groupe_id = self.utilisateur.get("groupe_id")
        if not groupe_id:      # compte étudiant sans groupe associé
            return page_en_construction(
                "Aucun groupe associé", ft.Icons.GROUPS_OUTLINED,
                "Contactez l'administration pour qu'un groupe soit associé à votre compte.")
        groupe = next((g for g in charger_json("groupes.json") if g["id"] == groupe_id), None)
        vue = VueEmploiDuTemps(self.page, fixe=("groupe", groupe_id))
        self.vue_edt = vue
        bouton = ft.OutlinedButton("Actualiser", icon=ft.Icons.REFRESH, height=44,
                                   on_click=lambda e: vue.actualiser())
        return ft.Column(expand=True, spacing=8, controls=[
            titre_page("Mon emploi du temps", f"Groupe {groupe['nom'] if groupe else groupe_id}",
                       action=ft.Row(spacing=8, controls=[bouton, barre_export(self.page, vue)])),
            vue.construire(),
        ])

    async def suivre_planning(self):
        """Relit le JSON partagé, y compris si l'admin travaille dans une autre fenêtre."""
        while True:
            await asyncio.sleep(2)
            if self.cle_active != "emploi_du_temps":
                continue
            comptes = charger_json("utilisateurs.json")
            compte = next((u for u in comptes if u["id"] == self.utilisateur["id"]), None)
            if compte is None or compte["role"] != "etudiant":
                self.on_logout()
                return
            if compte.get("groupe_id") != self.utilisateur.get("groupe_id"):
                self.utilisateur = compte
                self.afficher_page("emploi_du_temps")
            elif self.vue_edt:
                self.vue_edt.actualiser_si_modifie()

    def construire(self):
        self.zone.content = self._creer_page("emploi_du_temps")
        return ft.Column(
            expand=True, spacing=0,
            controls=[
                entete(self.page, "Espace Étudiant", self.utilisateur, self.on_logout),
                ft.Row(expand=True, spacing=0, controls=[self.barre.construire(), self.zone]),
            ],
        )