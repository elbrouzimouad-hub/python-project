"""Chaque page Flet dispose de son espace authentifié, y compris en mode web."""
import flet as ft


def espace_actif():
    espace = ft.context.page.session.store.get("etablissement")
    if espace is None:
        raise RuntimeError("Veuillez vous connecter à votre établissement.")
    return espace


def gestion():
    return espace_actif().gestion


def verrou():
    return espace_actif().verrou
