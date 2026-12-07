# -*- coding: utf-8 -*-
"""
statistiques_view.py : écran « Statistiques » (admin) : occupation des salles et charge des créneaux.
Les calculs sont dans statistiques.py ; ici, uniquement l'affichage.
"""
import flet as ft

from config import JOURS, SEUIL_SURCHARGE
from gui.donnees import horaires
from gui import theme
from gui.components import titre_page, carte_stat
from gui.statistiques import (occupation_par_salle, taux_global, charge_par_creneau,
                              creneaux_surcharges)


def _pourcent(x):
    return f"{x * 100:.0f} %"


class PageStatistiques:
    def _bloc(self, titre, sous_titre, contenu):
        """Carte blanche avec un titre, utilisée pour chaque section."""
        return ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER, border_radius=theme.RAYON, padding=22,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            content=ft.Column(spacing=14, controls=[
                ft.Column(spacing=2, tight=True, controls=[
                    ft.Text(titre, size=18, weight=ft.FontWeight.BOLD),
                    ft.Text(sous_titre, color=ft.Colors.ON_SURFACE_VARIANT, size=13)]),
                contenu]))

    def _barres_salles(self, salles):
        if not salles:
            return ft.Text("Aucune salle enregistrée", color=ft.Colors.ON_SURFACE_VARIANT)
        lignes = []
        for r in salles:
            couleur = ft.Colors.ERROR if r["taux"] >= SEUIL_SURCHARGE else ft.Colors.PRIMARY
            lignes.append(ft.Row(spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Text(r["salle"]["nom"], width=170, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                ft.ProgressBar(value=r["taux"], expand=True, bar_height=12, border_radius=6,
                               color=couleur, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST),
                ft.Text(f"{_pourcent(r['taux'])}  ({r['nb']}/{r['total']})", width=130,
                        text_align=ft.TextAlign.RIGHT),
            ]))
        return ft.Column(spacing=12, controls=lignes)

    def _carte_chaleur(self, nb_salles):
        """Grille jours × créneaux : plus la case est foncée, plus de salles sont occupées."""
        charge = charge_par_creneau()
        entetes = [ft.Container(width=84)] + [
            ft.Container(expand=1, alignment=ft.Alignment.CENTER, padding=ft.Padding.symmetric(vertical=8),
                         content=ft.Text(j, weight=ft.FontWeight.BOLD)) for j in JOURS]
        lignes = [ft.Row(controls=entetes, spacing=8)]
        for debut, fin in horaires():
            cellules = [ft.Container(width=84, alignment=ft.Alignment.CENTER,
                                     content=ft.Text(f"{debut}\n{fin}", text_align=ft.TextAlign.CENTER, size=12))]
            for jour in JOURS:
                c = charge[(jour, debut)]
                surcharge = c["nb"] > 0 and c["taux"] >= SEUIL_SURCHARGE
                cellules.append(ft.Container(
                    expand=1, height=54, border_radius=10, alignment=ft.Alignment.CENTER,
                    bgcolor=ft.Colors.with_opacity(0.15 + 0.85 * c["taux"], ft.Colors.PRIMARY)
                    if c["nb"] else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border=ft.Border.all(2, ft.Colors.ERROR) if surcharge else None,
                    content=ft.Text(f"{c['nb']}/{nb_salles}", weight=ft.FontWeight.BOLD,
                                    color="#FFFFFF" if c["taux"] >= 0.5 else ft.Colors.ON_SURFACE)))
            lignes.append(ft.Row(controls=cellules, spacing=8))
        return ft.Column(spacing=8, controls=lignes)

    def _liste_surcharges(self, surcharges, nb_salles):
        if not surcharges:
            return ft.Row(spacing=10, controls=[
                ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=theme.SUCCES),
                ft.Text(f"Aucun créneau surchargé (seuil : {_pourcent(SEUIL_SURCHARGE)} des salles occupées)")])
        return ft.Column(spacing=8, controls=[
            ft.Row(spacing=10, controls=[
                ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.ERROR),
                ft.Text(f"{jour} {debut} — {nb}/{nb_salles} salles occupées ({_pourcent(taux)})")])
            for jour, debut, nb, taux in surcharges])

    def construire(self):
        salles = occupation_par_salle()
        nb_salles = len(salles)
        surcharges = creneaux_surcharges()
        cartes = ft.Row(wrap=True, spacing=16, run_spacing=16, controls=[
            carte_stat("Taux d'occupation global", _pourcent(taux_global()), ft.Icons.INSIGHTS),
            carte_stat("Créneaux surchargés", len(surcharges), ft.Icons.WARNING_AMBER_ROUNDED),
            carte_stat("Salles jamais utilisées", sum(1 for r in salles if r["nb"] == 0),
                       ft.Icons.MEETING_ROOM_OUTLINED),
        ])
        return ft.Column(expand=True, spacing=22, scroll=ft.ScrollMode.AUTO, controls=[
            titre_page("Statistiques", "Occupation des salles et charge des créneaux sur la semaine"),
            cartes,
            self._bloc("Occupation par salle", "Part des créneaux de la semaine où chaque salle est utilisée",
                       self._barres_salles(salles)),
            self._bloc("Charge des créneaux",
                       "Nombre de salles occupées à chaque créneau (cadre rouge : créneau surchargé)",
                       self._carte_chaleur(nb_salles)),
            self._bloc("Créneaux surchargés", "Moments où presque toutes les salles sont prises",
                       self._liste_surcharges(surcharges, nb_salles)),
        ])