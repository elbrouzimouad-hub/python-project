# -*- coding: utf-8 -*-
"""
reservations_view.py : réservations de salles et indisponibilités.
  - ListeReservations         : liste (mode "admin" : accepter/refuser ; mode "enseignant" : suivi + annulation)
  - ouvrir_formulaire_reservation : formulaire de demande (enseignant)
  - PageIndisponibilites      : l'enseignant signale ses indisponibilités futures
"""
import flet as ft

from config import STATUTS
from gui import theme
from gui.components import FormDialog, confirmer, notifier, titre_page
from gui.donnees import charger_json
from gui.disponibilites import (libelles_creneaux, jour_de_date, creer_reservation,
                                changer_statut_reservation, supprimer_reservation,
                                creer_indisponibilite, supprimer_indisponibilite, reservations_affichees, tous_les_equipements)

# statut -> (libellé affiché, couleur)
AFFICHAGE_STATUTS = {
    STATUTS["EN_ATTENTE"]: ("En attente", theme.AVERTISSEMENT),
    STATUTS["ACCEPTEE"]: ("Acceptée", theme.SUCCES),
    STATUTS["REFUSEE"]: ("Refusée", theme.ERREUR),
}
TOUS = "tous"


def pastille_statut(statut):
    libelle, couleur = AFFICHAGE_STATUTS.get(statut, (statut, theme.GRIS))
    return ft.Container(bgcolor=couleur, border_radius=20,
                        padding=ft.Padding.symmetric(horizontal=12, vertical=4),
                        content=ft.Text(libelle, color="#FFFFFF", size=12, weight=ft.FontWeight.BOLD))


def _carte(icone, titre, sous_titre, droite):
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER, border_radius=theme.RAYON, padding=16,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        content=ft.Row(spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Container(width=48, height=48, border_radius=12, alignment=ft.Alignment.CENTER,
                         bgcolor=ft.Colors.SECONDARY_CONTAINER,
                         content=ft.Icon(icone, color=ft.Colors.PRIMARY)),
            ft.Column(spacing=2, tight=True, expand=True, controls=[
                ft.Text(titre, weight=ft.FontWeight.BOLD),
                ft.Text(sous_titre, color=ft.Colors.ON_SURFACE_VARIANT, size=13)]),
            *droite,
        ]))


def _vide(texte):
    return ft.Container(padding=40, alignment=ft.Alignment.CENTER,
                        content=ft.Text(texte, color=ft.Colors.ON_SURFACE_VARIANT))


# =====================================================================
# Liste des réservations
# =====================================================================
class ListeReservations:
    def __init__(self, page, mode="admin", utilisateur=None):
        self.page = page
        self.mode = mode
        self.utilisateur = utilisateur
        self.liste = ft.ListView(expand=True, spacing=8)
        self.filtre = None
        if mode == "admin":
            self.filtre = ft.Dropdown(
                label="Afficher", width=220, border_radius=theme.RAYON, value=STATUTS["EN_ATTENTE"],
                options=[ft.DropdownOption(key=TOUS, text="Toutes"),
                         ft.DropdownOption(key=STATUTS["EN_ATTENTE"], text="En attente"),
                         ft.DropdownOption(key=STATUTS["ACCEPTEE"], text="Acceptées"),
                         ft.DropdownOption(key=STATUTS["REFUSEE"], text="Refusées")],
                on_select=lambda e: self.rafraichir())
        self.rafraichir(maj=False)

    def rafraichir(self, maj=True):
        salles = {s["id"]: s["nom"] for s in charger_json("salles.json")}
        users = {u["id"]: u["nom"] for u in charger_json("utilisateurs.json")}
        reservations = reservations_affichees()
        if self.mode == "enseignant":
            reservations = [r for r in reservations if r["prof_id"] == self.utilisateur["id"]]
        if self.filtre and self.filtre.value != TOUS:
            reservations = [r for r in reservations if r["statut"] == self.filtre.value]
        reservations.sort(key=lambda r: r["id"], reverse=True)       # les plus récentes d'abord

        cartes = []
        for r in reservations:
            titre = (f"{salles.get(r['salle_id'], r['salle_id'])} — {jour_de_date(r['date'])} {r['date']} "
                     f"({r['creneau']})")
            sous_titre = r["motif"] if self.mode == "enseignant" else \
                f"{users.get(r['prof_id'], r['prof_id'])} • {r['motif']}"
            if r.get("equipement"):
                sous_titre += f" • Équipement demandé : {r['equipement']}"
            if r.get("materiel_mobile"):
                sous_titre += " • Attribué : " + ", ".join(r["materiel_mobile"])
            droite = [pastille_statut(r["statut"])]
            if r["statut"] == STATUTS["EN_ATTENTE"]:
                if self.mode == "admin":
                    droite += [
                        ft.Button("Accepter", icon=ft.Icons.CHECK, bgcolor=theme.SUCCES, color="#FFFFFF",
                                  on_click=lambda e, i=r["id"]: self._changer(i, STATUTS["ACCEPTEE"])),
                        ft.OutlinedButton("Refuser", icon=ft.Icons.CLOSE,
                                          on_click=lambda e, i=r["id"]: self._changer(i, STATUTS["REFUSEE"])),
                    ]
                else:
                    droite.append(ft.TextButton("Annuler", on_click=lambda e, i=r["id"]: self._annuler(i)))
            cartes.append(_carte(ft.Icons.EVENT_AVAILABLE_OUTLINED, titre, sous_titre, droite))
        self.liste.controls = cartes or [_vide("Aucune réservation à afficher")]
        if maj:
            self.liste.update()

    def _changer(self, reservation_id, statut):
        ok, message = changer_statut_reservation(reservation_id, statut)
        notifier(self.page, message, "succes" if ok else "erreur")
        self.rafraichir()

    def _annuler(self, reservation_id):
        confirmer(self.page, "Voulez-vous annuler cette demande de réservation ?",
                  lambda: self._annuler_confirme(reservation_id), titre="Annuler la demande",
                  texte_bouton="Annuler la demande")

    def _annuler_confirme(self, reservation_id):
        if not supprimer_reservation(reservation_id):
            notifier(self.page, "Annulation impossible.", "erreur")
            return
        notifier(self.page, "Demande annulée", "succes")
        self.rafraichir()

    def construire(self):
        controles = [self.filtre] if self.filtre else []
        controles.append(self.liste)
        return ft.Column(expand=True, spacing=14, controls=controles)


def ouvrir_formulaire_reservation(page, utilisateur, valeurs=None, on_done=None):
    """Formulaire de demande de réservation. valeurs : préremplissage (ex : depuis la recherche)."""
    champs = [
        {"cle": "salle_id", "label": "Salle", "type": "reference", "fichier": "salles.json", "affichage": "nom"},
        {"cle": "date", "label": "Date", "type": "date", "futur": True},
        {"cle": "creneau", "label": "Créneau", "type": "choix", "valeurs": libelles_creneaux()},
        {"cle": "equipement", "label": "Équipement demandé (facultatif)", "type": "choix",
         "valeurs": ["Aucun critère"] + tous_les_equipements(), "requis": False},
        {"cle": "motif", "label": "Motif (ex : séance de rattrapage)", "type": "text"},
    ]

    def envoyer(donnees):
        equipement = donnees.get("equipement")
        if equipement == "Aucun critère":
            equipement = None
        ok, message = creer_reservation(utilisateur["id"], donnees["salle_id"], donnees["date"],
                                        donnees["creneau"], donnees["motif"], equipement)
        notifier(page, message, "succes" if ok else "erreur")
        if ok and on_done:
            on_done()

    FormDialog(page, "Demande de réservation", champs, valeurs=valeurs, on_submit=envoyer).ouvrir()


# =====================================================================
# Indisponibilités de l'enseignant
# =====================================================================
class PageIndisponibilites:
    """utilisateur : l'enseignant connecté. Si None : mode administrateur (toutes les indisponibilités)."""

    def __init__(self, page, utilisateur=None):
        self.page = page
        self.utilisateur = utilisateur
        self.liste = ft.ListView(expand=True, spacing=8)
        self.rafraichir(maj=False)

    def rafraichir(self, maj=True):
        users = {u["id"]: u["nom"] for u in charger_json("utilisateurs.json")}
        toutes = charger_json("indisponibilites.json")
        if self.utilisateur:
            toutes = [i for i in toutes if i["prof_id"] == self.utilisateur["id"]]
        toutes.sort(key=lambda i: (i["date"], i["creneau"]))
        self.liste.controls = [
            _carte(ft.Icons.EVENT_BUSY_OUTLINED,
                   f"{jour_de_date(i['date'])} {i['date']} ({i['creneau']})",
                   i["motif"] if self.utilisateur else f"{users.get(i['prof_id'], i['prof_id'])} • {i['motif']}",
                   [ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.ERROR,
                                  tooltip="Supprimer", on_click=lambda e, d=i["id"]: self._supprimer(d))])
            for i in toutes
        ] or [_vide("Aucune indisponibilité signalée")]
        if maj:
            self.liste.update()

    def signaler(self, e=None):
        champs = []
        if self.utilisateur is None:        # l'admin choisit l'enseignant concerné
            champs.append({"cle": "prof_id", "label": "Enseignant", "type": "reference",
                           "fichier": "utilisateurs.json", "affichage": "nom",
                           "filtre": {"role": "prof"}})
        champs += [
            {"cle": "date", "label": "Date", "type": "date", "futur": True},
            {"cle": "creneau", "label": "Créneau", "type": "choix", "valeurs": libelles_creneaux()},
            {"cle": "motif", "label": "Motif", "type": "text"},
        ]
        FormDialog(self.page, "Signaler une indisponibilité", champs, on_submit=self._creer).ouvrir()

    def _creer(self, donnees):
        prof_id = self.utilisateur["id"] if self.utilisateur else donnees["prof_id"]
        ok, message, avertissement = creer_indisponibilite(
            prof_id, donnees["date"], donnees["creneau"], donnees["motif"])
        notifier(self.page, message, ("avertissement" if avertissement else "succes") if ok else "erreur")
        self.rafraichir()

    def _supprimer(self, indisponibilite_id):
        confirmer(self.page, "Supprimer cette indisponibilité ?",
                  lambda: self._supprimer_confirme(indisponibilite_id))

    def _supprimer_confirme(self, indisponibilite_id):
        if not supprimer_indisponibilite(indisponibilite_id):
            notifier(self.page, "Suppression impossible.", "erreur")
            return
        notifier(self.page, "Indisponibilité supprimée", "succes")
        self.rafraichir()

    def construire(self):
        bouton = ft.Button("Signaler une indisponibilité", icon=ft.Icons.ADD, height=44,
                           bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY, on_click=self.signaler)
        if self.utilisateur:
            titre, sous_titre = "Mes indisponibilités", "Signalez à l'avance vos absences pour que les séances soient réajustées"
        else:
            titre, sous_titre = "Disponibilités des enseignants", "Consultez et gérez les indisponibilités signalées"
        return ft.Column(expand=True, spacing=18, controls=[
            titre_page(titre, sous_titre, action=bouton),
            self.liste,
        ])