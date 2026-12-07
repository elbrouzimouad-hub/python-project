# -*- coding: utf-8 -*-
"""
theme.py : UNE SEULE source de style pour toute l'application (couleurs, thèmes clair/sombre).
"""
import flet as ft

# --- Palette de base (celle choisie dans Adobe Color) ---
BORDEAUX = "#73030D"
VIN = "#732F3B"
GRIS_CLAIR = "#F2F2F2"
GRIS = "#8C8C8C"
NOIR = "#0D0D0D"

# --- Couleurs de statut (utilisées pour les messages et badges) ---
SUCCES = "#2E7D32"
AVERTISSEMENT = "#ED8B00"
ERREUR = "#C62828"

RAYON = 14   # coins arrondis communs à toute l'application

STYLE_SURVOL_BOUTON = ft.ButtonStyle(
    elevation={ft.ControlState.HOVERED: 2},
    shadow_color={
        ft.ControlState.HOVERED: ft.Colors.with_opacity(
            0.24, ft.Colors.OUTLINE_VARIANT
        )
    },
    mouse_cursor={ft.ControlState.HOVERED: ft.MouseCursor.CLICK},
)


def theme_clair():
    """Palette du mode clair : fond gris clair, cartes blanches, bordeaux en couleur principale."""
    return ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=BORDEAUX, on_primary="#FFFFFF",
            secondary=VIN, on_secondary="#FFFFFF",
            secondary_container="#EBD5D9", on_secondary_container=BORDEAUX,
            surface=GRIS_CLAIR, on_surface=NOIR,
            surface_container="#FFFFFF",
            surface_container_highest="#E6E6E6",
            on_surface_variant="#5F5F5F",
            outline=GRIS, outline_variant="#D9D9D9",
            error=ERREUR, on_error="#FFFFFF",
        ),
        button_theme=ft.ButtonTheme(style=STYLE_SURVOL_BOUTON),
        filled_button_theme=ft.FilledButtonTheme(style=STYLE_SURVOL_BOUTON),
        outlined_button_theme=ft.OutlinedButtonTheme(style=STYLE_SURVOL_BOUTON),
        text_button_theme=ft.TextButtonTheme(style=STYLE_SURVOL_BOUTON),
        icon_button_theme=ft.IconButtonTheme(style=STYLE_SURVOL_BOUTON),
    )


def theme_sombre():
    """Palette du mode sombre : fond quasi noir, cartes gris foncé.
    Le bordeaux est légèrement éclairci pour rester lisible sur fond noir."""
    return ft.Theme(
        color_scheme=ft.ColorScheme(
            primary="#A8222F", on_primary="#FFFFFF",
            secondary=VIN, on_secondary="#FFFFFF",
            secondary_container="#3A1A20", on_secondary_container="#F2D6DA",
            surface=NOIR, on_surface=GRIS_CLAIR,
            surface_container="#1A1A1A",
            surface_container_highest="#262626",
            on_surface_variant=GRIS,
            outline="#5A5A5A", outline_variant="#2E2E2E",
            error="#E57373", on_error=NOIR,
        ),
        button_theme=ft.ButtonTheme(style=STYLE_SURVOL_BOUTON),
        filled_button_theme=ft.FilledButtonTheme(style=STYLE_SURVOL_BOUTON),
        outlined_button_theme=ft.OutlinedButtonTheme(style=STYLE_SURVOL_BOUTON),
        text_button_theme=ft.TextButtonTheme(style=STYLE_SURVOL_BOUTON),
        icon_button_theme=ft.IconButtonTheme(style=STYLE_SURVOL_BOUTON),
    )


def appliquer_theme(page, mode=ft.ThemeMode.LIGHT):
    """Enregistre les deux thèmes dans la page et active le mode demandé."""
    page.theme = theme_clair()
    page.dark_theme = theme_sombre()
    page.theme_mode = mode


def est_sombre(page):
    return page.theme_mode == ft.ThemeMode.DARK


def basculer_theme(page):
    """Passe du clair au sombre (et inversement), puis rafraîchit l'écran."""
    page.theme_mode = ft.ThemeMode.LIGHT if est_sombre(page) else ft.ThemeMode.DARK
    page.update()


# Couleurs des modules dans la grille d'emploi du temps (assez foncées pour du texte blanc,
# lisibles en mode clair comme en mode sombre). Le 1er module reçoit la 1re couleur, etc.
COULEURS_MODULES = [
    "#73030D",  # bordeaux
    "#1F6F8B",  # bleu pétrole
    "#2E7D32",  # vert
    "#B26A00",  # ambre foncé
    "#5E35B1",  # violet
    "#00796B",  # turquoise foncé
    "#AD1457",  # rose foncé
    "#455A64",  # gris bleuté
]