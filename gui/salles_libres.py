# -*- coding: utf-8 -*-
"""
salles_libres.py : recherche d'une salle libre (enseignant et étudiant).
Critères : date, créneau, capacité minimale, équipement.
Si on_reserver est fourni (enseignant), chaque résultat a un bouton « Réserver ».
"""
import datetime
import flet as ft

from gui import theme
from gui.disponibilites import (libelles_creneaux, decouper_creneau, jour_de_date,
                                salles_libres, tous_les_equipements)

AUCUN_CRITERE = "tous"


class RechercheSalles:
    def __init__(self, page, on_reserver=None):
        self.page = page
        self.on_reserver = on_reserver
        self.champ_date = ft.TextField(
            label="Date", value=datetime.date.today().isoformat(), hint_text="AAAA-MM-JJ",
            width=170, border_radius=theme.RAYON, on_submit=self.rechercher)
        creneaux = libelles_creneaux()
        self.dd_creneau = ft.Dropdown(
            label="Créneau", width=190, border_radius=theme.RAYON, value=creneaux[0],
            options=[ft.DropdownOption(key=c, text=c) for c in creneaux])
        self.champ_capacite = ft.TextField(
            label="Capacité min.", width=150, border_radius=theme.RAYON, on_submit=self.rechercher)
        self.dd_equipement = ft.Dropdown(
            label="Équipement", width=230, border_radius=theme.RAYON, value=AUCUN_CRITERE,
            options=[ft.DropdownOption(key=AUCUN_CRITERE, text="Aucun critère")] +
                    [ft.DropdownOption(key=e, text=e) for e in tous_les_equipements()])
        self.bouton = ft.Button("Rechercher", icon=ft.Icons.SEARCH, height=48,
                                bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                                on_click=self.rechercher)
        self.resume = ft.Text("", color=ft.Colors.ON_SURFACE_VARIANT)
        self.liste = ft.ListView(expand=True, spacing=8)
        self.rechercher(maj=False)          # première recherche avec les valeurs par défaut

    def rechercher(self, e=None, maj=True):
        # 1) validation des critères
        self.champ_date.error = self.champ_capacite.error = None
        try:
            date = datetime.date.fromisoformat((self.champ_date.value or "").strip())
        except ValueError:
            date = None
            self.champ_date.error = "Date invalide (AAAA-MM-JJ)"
        brut = (self.champ_capacite.value or "").strip()
        if brut and not brut.isdigit():
            self.champ_capacite.error = "Nombre entier"
        if self.champ_date.error or self.champ_capacite.error:
            if maj:
                self.page.update()
            return

        # 2) recherche (la logique est dans disponibilites.py)
        date_iso = date.isoformat()
        debut, fin = decouper_creneau(self.dd_creneau.value)
        equipement = None if self.dd_equipement.value == AUCUN_CRITERE else self.dd_equipement.value
        salles = salles_libres(date_iso, debut, int(brut) if brut else 0, equipement)

        # 3) affichage
        self.resume.value = (f"{len(salles)} salle(s) libre(s) le {jour_de_date(date_iso)} {date_iso} "
                             f"de {debut} à {fin}")
        if salles:
            self.liste.controls = [self._carte(s, date_iso) for s in salles]
        else:
            self.liste.controls = [ft.Container(
                padding=40, alignment=ft.Alignment.CENTER,
                content=ft.Text("Aucune salle libre avec ces critères", color=ft.Colors.ON_SURFACE_VARIANT))]
        if maj:
            self.page.update()

    def _carte(self, salle, date_iso):
        fixes = salle.get("equipements", [])
        equipements = ", ".join(fixes) or "Aucun équipement fixe"
        recherche = self.dd_equipement.value
        if recherche and recherche != AUCUN_CRITERE and recherche.lower() not in {e.strip().lower() for e in fixes}:
            equipements += f" • {recherche} disponible en matériel mobile"
        controles = [
            ft.Container(width=48, height=48, border_radius=12, alignment=ft.Alignment.CENTER,
                         bgcolor=ft.Colors.SECONDARY_CONTAINER,
                         content=ft.Icon(ft.Icons.MEETING_ROOM_OUTLINED, color=ft.Colors.PRIMARY)),
            ft.Column(spacing=2, tight=True, expand=True, controls=[
                ft.Text(salle["nom"], weight=ft.FontWeight.BOLD, size=16),
                ft.Text(f"{salle['type']} • {salle['capacite']} places • {equipements}",
                        color=ft.Colors.ON_SURFACE_VARIANT, size=13)]),
        ]
        if self.on_reserver:
            valeurs = {"salle_id": salle["id"], "date": date_iso, "creneau": self.dd_creneau.value}
            if self.dd_equipement.value != AUCUN_CRITERE:
                valeurs["equipement"] = self.dd_equipement.value
            controles.append(ft.Button("Réserver", icon=ft.Icons.EVENT_AVAILABLE_OUTLINED,
                                       on_click=lambda e, v=valeurs: self.on_reserver(v)))
        return ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER, border_radius=theme.RAYON, padding=14,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Row(controls=controles, spacing=14,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER))

    def construire(self):
        return ft.Column(expand=True, spacing=16, controls=[
            ft.Row(wrap=True, spacing=12, run_spacing=12, controls=[
                self.champ_date, self.dd_creneau, self.champ_capacite, self.dd_equipement, self.bouton]),
            self.resume,
            self.liste,
        ])