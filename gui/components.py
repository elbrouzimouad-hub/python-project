# -*- coding: utf-8 -*-
"""
components.py : composants réutilisables (écrits une seule fois, utilisés partout).

Sommaire :
  - logo_etablissement, bouton_theme, notifier, entete      (éléments communs)
  - titre_page, carte_stat, page_en_construction            (petits blocs d'affichage)
  - confirmer                                               (boîte de confirmation)
  - FormDialog                                              (formulaire générique)
  - TableauDonnees                                          (tableau avec recherche et tri)
  - PageCrud                                                (page complète Ajouter/Modifier/Supprimer)
  - BarreLaterale                                           (menu de gauche)
"""
import re
import datetime
import flet as ft

from config import ETABLISSEMENT
from gui.session_etablissement import espace_actif
from gui import theme
from gui.donnees import (charger_json, ajouter_element, modifier_element, supprimer_element, verrou)

class _Vide(dict):
    """Dictionnaire qui renvoie « » pour une clé absente (évite une erreur dans format_map)."""
    def __missing__(self, cle):
        return ""


def libelle_element(element, modele):
    """Texte d'un élément. modele = un nom de champ ("nom") ou un modèle ("{prenom} {nom}")."""
    if "{" in modele:
        return modele.format_map(_Vide(element))
    return str(element.get(modele, element["id"]))


def _survol_bouton(e):
    dessus = str(e.data).lower() == "true"
    e.control.shadow = (
        ft.BoxShadow(
            blur_radius=5,
            color=ft.Colors.with_opacity(0.24, ft.Colors.OUTLINE_VARIANT),
        )
        if dessus else None
    )
    e.control.update()


# =====================================================================
# Éléments communs
# =====================================================================
def logo_etablissement(taille=72, inverse=False):
    """Logo de l'établissement si défini dans config.py, sinon une icône par défaut.
    inverse=True : version claire (cercle blanc) pour les fonds bordeaux/sombres."""
    if ETABLISSEMENT["logo"]:
        return ft.Image(src=ETABLISSEMENT["logo"], width=taille, height=taille,
                        fit=ft.BoxFit.CONTAIN)
    return ft.Container(
        width=taille, height=taille, border_radius=taille / 2,
        bgcolor="#FFFFFF" if inverse else ft.Colors.PRIMARY,
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.SCHOOL,
                        color=theme.BORDEAUX if inverse else ft.Colors.ON_PRIMARY,
                        size=taille * 0.5),
    )


def bouton_theme(page):
    """Bouton rond qui bascule entre le mode clair et le mode sombre."""
    def icone():
        return ft.Icons.LIGHT_MODE if theme.est_sombre(page) else ft.Icons.DARK_MODE

    bouton = ft.IconButton(icon=icone(), tooltip="Changer le thème")

    def au_clic(e):
        theme.basculer_theme(page)      # change le mode et rafraîchit la page
        bouton.icon = icone()           # change l'icône du bouton
        bouton.update()

    bouton.on_click = au_clic
    return bouton


def notifier(page, message, type_="info"):
    """Petite notification en bas de l'écran (toast). type_ : info, succes, erreur, avertissement."""
    couleurs = {
        "info": theme.VIN,
        "succes": theme.SUCCES,
        "erreur": theme.ERREUR,
        "avertissement": theme.AVERTISSEMENT,
    }
    page.show_dialog(
        ft.SnackBar(content=ft.Text(message, color="#FFFFFF"),
                    bgcolor=couleurs.get(type_, theme.VIN))
    )


def entete(page, titre, utilisateur, on_logout):
    """Barre du haut commune aux trois espaces : logo, titre, thème, nom, déconnexion."""
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        padding=ft.Padding.symmetric(vertical=10, horizontal=24),
        content=ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=14,
            controls=[
                logo_etablissement(40),
                ft.Column(
                    spacing=0, tight=True,
                    controls=[
                        ft.Text(espace_actif().sigle, weight=ft.FontWeight.BOLD, size=16),
                        ft.Text(titre, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                ),
                ft.Container(expand=True),   # espace vide qui pousse le reste à droite
                bouton_theme(page),
                ft.Text(utilisateur["nom"]),
                ft.IconButton(icon=ft.Icons.LOGOUT, tooltip="Se déconnecter",
                              on_click=lambda e: on_logout()),
            ],
        ),
    )


# =====================================================================
# Petits blocs d'affichage
# =====================================================================
def titre_page(titre, sous_titre=None, action=None):
    """Titre d'une page, avec un sous-titre et éventuellement un bouton d'action à droite."""
    textes = [ft.Text(titre, size=26, weight=ft.FontWeight.BOLD)]
    if sous_titre:
        textes.append(ft.Text(sous_titre, color=ft.Colors.ON_SURFACE_VARIANT))
    ligne = [ft.Column(spacing=2, tight=True, controls=textes), ft.Container(expand=True)]
    if action is not None:
        ligne.append(action)
    return ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=ligne)


def carte_stat(titre, valeur, icone):
    """Carte de statistique du tableau de bord : icône, grand nombre, légende."""
    return ft.Container(
        width=250, padding=20, border_radius=theme.RAYON,
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        content=ft.Row(
            spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    width=52, height=52, border_radius=12,
                    bgcolor=ft.Colors.SECONDARY_CONTAINER, alignment=ft.Alignment.CENTER,
                    content=ft.Icon(icone, color=ft.Colors.PRIMARY, size=28),
                ),
                ft.Column(
                    spacing=0, tight=True,
                    controls=[
                        ft.Text(str(valeur), size=30, weight=ft.FontWeight.BOLD),
                        ft.Text(titre, size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                ),
            ],
        ),
    )


def page_en_construction(titre, icone, texte="Cette section sera développée dans une prochaine étape."):
    """Page provisoire pour les sections pas encore développées."""
    return ft.Column(
        expand=True, alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12,
        controls=[
            ft.Icon(icone, size=64, color=ft.Colors.OUTLINE),
            ft.Text(titre, size=24, weight=ft.FontWeight.BOLD),
            ft.Text(texte, color=ft.Colors.ON_SURFACE_VARIANT),
        ],
    )


# =====================================================================
# Boîte de confirmation
# =====================================================================
def confirmer(page, message, on_confirm, titre="Confirmation", texte_bouton="Supprimer"):
    """Affiche une boîte « Êtes-vous sûr ? ». on_confirm() n'est appelée que si l'on valide."""
    def oui(e):
        page.pop_dialog()
        on_confirm()

    def non(e):
        page.pop_dialog()

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(titre),
            content=ft.Text(message),
            actions=[
                ft.TextButton("Annuler", on_click=non),
                ft.Button(texte_bouton, bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR,
                          on_click=oui),
            ],
        )
    )


# =====================================================================
# Formulaire générique
# =====================================================================
class FormDialog:
    """
    Formulaire (fenêtre popup) généré à partir d'une LISTE DE CHAMPS.
    Un champ est un dictionnaire :
        {"cle": "nom", "label": "Nom", "type": "text"}
    Types possibles :
        text | int | email | password | liste (valeurs séparées par des virgules)
        choix      -> ajouter  "valeurs": ["a", "b"]
        reference  -> ajouter  "fichier": "filieres.json", "affichage": "nom"
    Option : "requis": False pour un champ facultatif.
    """

    def __init__(self, page, titre, champs, valeurs=None, on_submit=None):
        self.page = page
        self.champs = champs
        self.on_submit = on_submit
        valeurs = valeurs or {}
        self.widgets = {c["cle"]: self._creer_widget(c, valeurs.get(c["cle"], c.get("fixe"))) for c in champs}

        self.dialogue = ft.AlertDialog(
            modal=True,
            title=ft.Text(titre),
            content=ft.Column(controls=list(self.widgets.values()),
                              tight=True, spacing=14, width=440, scroll=ft.ScrollMode.AUTO),
            actions=[
                ft.TextButton("Annuler", on_click=self.fermer),
                ft.Button("Enregistrer", bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                          on_click=self.valider),
            ],
        )

    def _creer_widget(self, champ, valeur):
        """Crée le bon contrôle selon le type du champ."""
        type_ = champ["type"]
        if type_ in ("choix", "reference"):
            if type_ == "choix":
                options = [ft.DropdownOption(key=v, text=v) for v in champ["valeurs"]]
            else:
                options = [ft.DropdownOption(key=e["id"], text=libelle_element(e, champ["affichage"]))
                           for e in charger_json(champ["fichier"])
                           if all(e.get(k) == v for k, v in champ.get("filtre", {}).items())]
            return ft.Dropdown(label=champ["label"], options=options, value=valeur or None,
                               width=420, border_radius=theme.RAYON)
        if isinstance(valeur, list):
            texte = ", ".join(valeur)
        else:
            texte = "" if valeur is None else str(valeur)
        return ft.TextField(
            label=champ["label"], value=texte, width=420, border_radius=theme.RAYON,
            read_only="fixe" in champ, password=(type_ == "password"), can_reveal_password=(type_ == "password"),
            hint_text={"liste": "Séparez les valeurs par des virgules", "date": "AAAA-MM-JJ"}.get(type_),
        )

    def ouvrir(self):
        self.page.show_dialog(self.dialogue)

    def fermer(self, e=None):
        self.page.pop_dialog()

    def valider(self, e=None):
        """Vérifie chaque champ ; affiche les erreurs en rouge ; sinon envoie les données."""
        resultat, erreur_trouvee = {}, False
        for champ in self.champs:
            widget = self.widgets[champ["cle"]]
            brut = (widget.value or "").strip()
            type_ = champ["type"]
            message = None
            valeur = brut

            if not brut:
                if champ.get("requis", True):
                    message = "Champ obligatoire"
                valeur = [] if type_ == "liste" else ""
            elif type_ == "int":
                if "fixe" in champ:
                    valeur = champ["fixe"]
                elif brut.isdigit() and int(brut) > 0:
                    valeur = int(brut)
                else:
                    message = "Entrez un nombre entier positif"
            elif type_ == "email":
                if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", brut):
                    message = "Adresse e-mail invalide"
            elif type_ == "liste":
                valeur = [x.strip() for x in brut.split(",") if x.strip()]
            elif type_ == "date":
                try:
                    date = datetime.date.fromisoformat(brut)
                    if champ.get("futur") and date < datetime.date.today():
                        message = "La date doit être aujourd'hui ou plus tard"
                except ValueError:
                    message = "Date invalide (format AAAA-MM-JJ)"

            # TextField utilise .error ; Dropdown utilise .error_text
            if isinstance(widget, ft.Dropdown):
                widget.error_text = message
            else:
                widget.error = message
            if message:
                erreur_trouvee = True
            resultat[champ["cle"]] = valeur

        if erreur_trouvee:
            self.page.update()
            return
        self.fermer()
        self.on_submit(resultat)


# =====================================================================
# Tableau avec recherche et tri
# =====================================================================
class TableauDonnees:
    """
    Tableau construit avec des Row (plus souple et plus joli qu'un DataTable).
    colonnes = [{"cle": "nom", "titre": "Nom", "largeur": 2, "reference": ("filieres.json", "nom")}, ...]
      - largeur   : poids de la colonne (comme `weight` en grid), 1 par défaut
      - reference : affiche le champ « nom » de l'élément dont l'id est stocké (au lieu de l'id brut)
    """
    LARGEUR_ACTIONS = 100

    def __init__(self, page, colonnes, on_modifier, on_supprimer):
        self.page = page
        self.colonnes = colonnes
        self.on_modifier = on_modifier
        self.on_supprimer = on_supprimer
        self.lignes = []
        self.references = {}
        self.requete = ""
        self.tri_cle = None
        self.tri_inverse = False

        self.champ_recherche = ft.TextField(
            hint_text="Rechercher...", prefix_icon=ft.Icons.SEARCH, width=380,
            dense=True, border_radius=theme.RAYON, on_change=self._on_recherche,
        )
        self.compteur = ft.Text("", color=ft.Colors.ON_SURFACE_VARIANT)
        self.entetes = ft.Row(spacing=0)
        self.liste = ft.ListView(expand=True, spacing=6)

    # ---------- données ----------
    def definir_lignes(self, lignes, maj=True):
        self.lignes = lignes
        # on prépare les dictionnaires id -> nom pour les colonnes "reference"
        self.references = {}
        for col in self.colonnes:
            if "reference" in col:
                fichier, champ = col["reference"]
                self.references[col["cle"]] = {e["id"]: libelle_element(e, champ)
                                               for e in charger_json(fichier)}
        self._rafraichir(maj=maj)

    def _texte(self, ligne, col):
        """Texte à afficher dans une cellule."""
        valeur = ligne.get(col["cle"], "")
        if col["cle"] in self.references:
            return str(self.references[col["cle"]].get(valeur, valeur))
        if isinstance(valeur, list):
            return ", ".join(valeur)
        return str(valeur)

    def _lignes_visibles(self):
        lignes = self.lignes
        if self.requete:
            q = self.requete.lower()
            lignes = [l for l in lignes
                      if any(q in self._texte(l, c).lower() for c in self.colonnes)]
        if self.tri_cle:
            col = next(c for c in self.colonnes if c["cle"] == self.tri_cle)

            def cle_tri(l):
                v = l.get(col["cle"], "")
                return v if isinstance(v, (int, float)) else self._texte(l, col).lower()
            lignes = sorted(lignes, key=cle_tri, reverse=self.tri_inverse)
        return lignes

    # ---------- événements ----------
    def _on_recherche(self, e):
        self.requete = (self.champ_recherche.value or "").strip()
        self._rafraichir()

    def _trier(self, cle):
        if self.tri_cle == cle:
            self.tri_inverse = not self.tri_inverse    # 2e clic : ordre inversé
        else:
            self.tri_cle, self.tri_inverse = cle, False
        self._rafraichir()

    def _survol(self, e):
        """Change la couleur de la ligne quand la souris passe dessus."""
        dessus = str(e.data).lower() == "true"
        e.control.bgcolor = (ft.Colors.SURFACE_CONTAINER_HIGHEST if dessus
                             else ft.Colors.SURFACE_CONTAINER)
        e.control.update()

    # ---------- construction de l'affichage ----------
    def _construire_entetes(self):
        cellules = []
        for col in self.colonnes:
            fleche = ""
            if self.tri_cle == col["cle"]:
                fleche = "  ▼" if self.tri_inverse else "  ▲"
            cellules.append(ft.Container(
                expand=col.get("largeur", 1), ink=True, border_radius=6,
                on_hover=_survol_bouton,
                on_click=lambda e, c=col["cle"]: self._trier(c),
                content=ft.Text(col["titre"] + fleche, weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE_VARIANT, size=13),
            ))
        cellules.append(ft.Container(width=self.LARGEUR_ACTIONS))
        return cellules

    def _construire_ligne(self, ligne):
        cellules = [
            ft.Container(
                expand=col.get("largeur", 1),
                content=ft.Text(self._texte(ligne, col), max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS),
            )
            for col in self.colonnes
        ]
        cellules.append(ft.Row(
            width=self.LARGEUR_ACTIONS, spacing=0, alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip="Modifier", icon_size=20,
                              on_click=lambda e, l=ligne: self.on_modifier(l)),
                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, tooltip="Supprimer", icon_size=20,
                              icon_color=ft.Colors.ERROR,
                              on_click=lambda e, l=ligne: self.on_supprimer(l)),
            ],
        ))
        return ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER, border_radius=10,
            padding=ft.Padding.symmetric(vertical=4, horizontal=16),
            on_hover=self._survol,
            content=ft.Row(controls=cellules, spacing=0,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )

    def _rafraichir(self, maj=True):
        visibles = self._lignes_visibles()
        self.entetes.controls = self._construire_entetes()
        if visibles:
            self.liste.controls = [self._construire_ligne(l) for l in visibles]
        else:
            self.liste.controls = [ft.Container(
                padding=40, alignment=ft.Alignment.CENTER,
                content=ft.Text("Aucun résultat", color=ft.Colors.ON_SURFACE_VARIANT))]
        self.compteur.value = f"{len(visibles)} élément(s)"
        if maj:
            self.entetes.update()
            self.liste.update()
            self.compteur.update()

    def construire(self):
        return ft.Column(
            expand=True, spacing=10,
            controls=[
                ft.Row([self.champ_recherche, ft.Container(expand=True), self.compteur],
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=self.entetes),
                self.liste,
            ],
        )


# =====================================================================
# Page CRUD complète (utilisée pour Utilisateurs, Filières, Groupes, Modules, Salles)
# =====================================================================
class PageCrud:
    """
    Une page « liste + ajouter / modifier / supprimer » pour UNE entité.
    On l'écrit une fois ; chaque entité l'utilise avec sa propre configuration.
    """

    def __init__(self, page, titre, fichier, champs, colonnes, prefixe_id, libelle_ajout):
        self.page = page
        self.titre = titre
        self.fichier = fichier
        self.champs = champs
        self.prefixe_id = prefixe_id
        self.libelle_ajout = libelle_ajout
        self.tableau = TableauDonnees(page, colonnes, self.modifier, self.supprimer)
        self.tableau.definir_lignes(charger_json(fichier), maj=False)

    def construire(self):
        bouton_ajout = ft.Button(self.libelle_ajout, icon=ft.Icons.ADD,
                                 bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                                 height=44, on_click=lambda e: self.ajouter())
        return ft.Column(
            expand=True, spacing=18,
            controls=[
                titre_page(self.titre, "Gérez les enregistrements : ajout, modification, suppression",
                           action=bouton_ajout),
                self.tableau.construire(),
            ],
        )

    def _recharger(self):
        self.tableau.definir_lignes(charger_json(self.fichier))

    def _prochain_id(self):
        """Génère l'identifiant suivant : U001, U002, ... (préfixe + numéro)."""
        numeros = []
        for e in charger_json(self.fichier):
            suffixe = str(e["id"])[len(self.prefixe_id):]
            if suffixe.isdigit():
                numeros.append(int(suffixe))
        return f"{self.prefixe_id}{(max(numeros) if numeros else 0) + 1:03d}"

    # ---------- actions ----------
    def ajouter(self):
        FormDialog(self.page, self.libelle_ajout, self.champs, on_submit=self._creer).ouvrir()

    def _creer(self, donnees):
        with verrou():
            donnees["id"] = self._prochain_id()
            ok = ajouter_element(self.fichier, donnees)
        if not ok:
            notifier(self.page, "Ajout impossible.", "erreur")
            return
        self._recharger()
        notifier(self.page, "Enregistrement ajouté", "succes")

    def modifier(self, ligne):
        champs = self.champs
        if self.fichier == "utilisateurs.json":
            champs = [{**c, "requis": False, "label": "Nouveau mot de passe (facultatif)"}
                      if c["cle"] == "password" else c for c in champs]
            ligne = {**ligne, "password": ""}
        FormDialog(self.page, "Modifier", champs, valeurs=ligne,
                   on_submit=lambda donnees: self._mettre_a_jour(ligne["id"], donnees)).ouvrir()

    def _mettre_a_jour(self, id_, donnees):
        donnees["id"] = id_
        if not modifier_element(self.fichier, id_, donnees):
            notifier(self.page, "Modification non enregistrée.", "erreur")
            return
        self._recharger()
        notifier(self.page, "Enregistrement modifié", "succes")

    def supprimer(self, ligne):
        nom = ligne.get("nom") or ligne["id"]
        confirmer(self.page, f"Voulez-vous vraiment supprimer « {nom} » ? Cette action est définitive.",
                  lambda: self._supprimer_confirme(ligne["id"]))

    def _supprimer_confirme(self, id_):
        if not supprimer_element(self.fichier, id_):
            notifier(self.page, "Suppression impossible. Vérifiez si l’élément est encore utilisé.", "erreur")
            return
        self._recharger()
        notifier(self.page, "Enregistrement supprimé", "succes")


# =====================================================================
# Barre latérale (menu de gauche)
# =====================================================================
class BarreLaterale:
    """
    Menu vertical avec des sections.
    sections = [("TITRE DE SECTION", [("cle", "Libellé", icône), ...]), ...]
    Un clic sur un élément appelle on_select(cle).
    """

    def __init__(self, sections, on_select, cle_initiale):
        self.sections = sections
        self.on_select = on_select
        self.cle_active = cle_initiale
        self.elements = {}    # cle -> (conteneur, icône, texte)

    def _style(self, cle, actif):
        conteneur, icone, texte = self.elements[cle]
        conteneur.bgcolor = ft.Colors.SECONDARY_CONTAINER if actif else ft.Colors.TRANSPARENT
        icone.color = ft.Colors.PRIMARY if actif else ft.Colors.ON_SURFACE_VARIANT
        texte.color = ft.Colors.ON_SECONDARY_CONTAINER if actif else ft.Colors.ON_SURFACE
        texte.weight = ft.FontWeight.BOLD if actif else ft.FontWeight.NORMAL

    def selectionner(self, cle):
        """Met en évidence l'élément cliqué, puis prévient la vue."""
        if cle != self.cle_active:
            ancien = self.cle_active
            self.cle_active = cle
            for k in (ancien, cle):
                self._style(k, k == cle)
                self.elements[k][0].update()
        self.on_select(cle)

    def construire(self):
        controles = []
        for titre_section, elements in self.sections:
            if titre_section:
                controles.append(ft.Container(
                    padding=ft.Padding.only(left=14, top=18, bottom=4),
                    content=ft.Text(titre_section, size=11, weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.ON_SURFACE_VARIANT)))
            for cle, libelle, icone_nom in elements:
                icone = ft.Icon(icone_nom, size=22)
                texte = ft.Text(libelle, size=14)
                conteneur = ft.Container(
                    border_radius=10, ink=True,
                    padding=ft.Padding.symmetric(vertical=11, horizontal=14),
                    on_hover=_survol_bouton,
                    on_click=lambda e, k=cle: self.selectionner(k),
                    content=ft.Row([icone, texte], spacing=14),
                )
                self.elements[cle] = (conteneur, icone, texte)
                self._style(cle, cle == self.cle_active)
                controles.append(conteneur)
        return ft.Container(
            width=260, padding=12, bgcolor=ft.Colors.SURFACE_CONTAINER,
            content=ft.Column(controls=controles, spacing=2, scroll=ft.ScrollMode.AUTO),
        )
