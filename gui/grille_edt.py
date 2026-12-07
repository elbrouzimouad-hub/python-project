# -*- coding: utf-8 -*-
"""
grille_edt.py : la grille d'emploi du temps (colonnes = jours, lignes = créneaux, cases colorées).

  - GrilleEmploiDuTemps : dessine la grille à partir d'une liste de séances
  - VueEmploiDuTemps    : grille + filtres (par groupe, enseignant ou salle)

Champs préparés pour l'affichage après jointure avec affectations.json :
  {"id", "module_id", "prof_id", "groupe_id", "salle_id",
   "jour", "heure_debut", "heure_fin", "type"}
"""
import os
from datetime import date
import flet as ft

from config import JOURS
from gui.donnees import horaires
from gui import export, theme
from gui.components import notifier
from gui.donnees import charger_json, lundi_de_semaine, planning_affiche

HAUTEUR_CELLULE = 108
LARGEUR_HORAIRE = 84


class GrilleEmploiDuTemps:
    def __init__(self, page, vue="groupe", on_clic=None):
        """
        vue : dimension déjà filtrée ("groupe", "enseignant" ou "salle") ; on ne la répète pas
              dans les cases, puisqu'elle est identique pour toutes les séances affichées.
        on_clic(seance) : appelée au clic sur une case (par défaut : fenêtre de détails).
        """
        self.page = page
        self.vue = vue
        self.on_clic = on_clic or self.afficher_details
        self.seances = []
        self.nb_conflits = 0
        self.nb_hors_creneau = 0
        self.conteneur = ft.Column(spacing=8)

    # ---------- données ----------
    def _charger_references(self):
        """Prépare des dictionnaires id -> élément pour retrouver rapidement les noms."""
        modules = charger_json("modules.json")
        self.modules = {m["id"]: m for m in modules}
        self.position_module = {m["id"]: i for i, m in enumerate(modules)}
        self.salles = {s["id"]: s for s in charger_json("salles.json")}
        self.groupes = {g["id"]: g for g in charger_json("groupes.json")}
        self.utilisateurs = {u["id"]: u for u in charger_json("utilisateurs.json")}

    def _couleur(self, module_id):
        position = self.position_module.get(module_id, 0)
        return theme.COULEURS_MODULES[position % len(theme.COULEURS_MODULES)]

    def _nom_salle(self, s):
        return self.salles.get(s["salle_id"], {}).get("nom", s["salle_id"])

    def _nom_groupe(self, s):
        return self.groupes.get(s["groupe_id"], {}).get("nom", s["groupe_id"])

    def _nom_enseignant(self, s):
        u = self.utilisateurs.get(s["prof_id"])
        return u["nom"] if u else s["prof_id"]

    # ---------- mise à jour ----------
    def mettre_a_jour(self, seances, vue=None, maj=True):
        self.seances = seances
        if vue:
            self.vue = vue
        self._charger_references()
        self.conteneur.controls = self._construire_contenu()
        if maj:
            self.conteneur.update()

    def construire(self):
        return self.conteneur

    # ---------- dessin ----------
    def _construire_contenu(self):
        # 1) on range chaque séance dans sa case (jour, heure de début)
        cases = {}
        self.nb_hors_creneau = 0
        debuts = [c[0] for c in horaires()]
        for s in self.seances:
            if s["jour"] in JOURS and s["heure_debut"] in debuts:
                cases.setdefault((s["jour"], s["heure_debut"]), []).append(s)
            else:
                self.nb_hors_creneau += 1
        # plusieurs séances dans la même case = conflit
        self.nb_conflits = sum(1 for liste in cases.values() if len(liste) > 1)

        contenu = []
        avertissements = self._construire_avertissements()
        if avertissements:
            contenu.append(avertissements)
        contenu.append(self._construire_legende())

        # 2) ligne des jours
        entetes = [ft.Container(width=LARGEUR_HORAIRE)]
        for jour in JOURS:
            entetes.append(ft.Container(
                expand=1, padding=ft.Padding.symmetric(vertical=10), border_radius=10,
                bgcolor=ft.Colors.SURFACE_CONTAINER, alignment=ft.Alignment.CENTER,
                content=ft.Text(jour, weight=ft.FontWeight.BOLD, size=14),
            ))
        contenu.append(ft.Row(controls=entetes, spacing=8))

        # 3) une ligne par créneau
        for debut, fin in horaires():
            ligne = [ft.Container(
                width=LARGEUR_HORAIRE, height=HAUTEUR_CELLULE, alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    tight=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(debut, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text(fin, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ]),
            )]
            for jour in JOURS:
                ligne.append(self._construire_case(cases.get((jour, debut), [])))
            contenu.append(ft.Row(controls=ligne, spacing=8))
        return contenu

    def _construire_case(self, seances):
        if not seances:     # case vide : simple cadre discret
            return ft.Container(expand=1, height=HAUTEUR_CELLULE, border_radius=10,
                                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT))
        conflit = len(seances) > 1
        return ft.Container(
            expand=1, height=HAUTEUR_CELLULE, border_radius=12,
            border=ft.Border.all(2, ft.Colors.ERROR) if conflit else None,
            content=ft.Column(spacing=3, controls=[self._construire_carte(s, conflit) for s in seances]),
        )

    def _construire_carte(self, s, compact):
        module = self.modules.get(s["module_id"], {})
        # lignes de détail : on n'affiche pas la dimension déjà filtrée
        details = []
        if self.vue != "salle":
            details.append(self._nom_salle(s))
        if self.vue != "enseignant":
            details.append(self._nom_enseignant(s))
        if self.vue != "groupe":
            details.append(self._nom_groupe(s))
        if compact:
            details = details[:1]

        textes = [
            ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Text(module.get("code", s["module_id"]), weight=ft.FontWeight.BOLD, size=13,
                        color="#FFFFFF", expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Container(
                    bgcolor="#33FFFFFF", border_radius=6,
                    padding=ft.Padding.symmetric(horizontal=6, vertical=1),
                    content=ft.Text(s["type"], size=10, weight=ft.FontWeight.BOLD, color="#FFFFFF")),
            ]),
        ]
        if not compact:
            textes.append(ft.Text(module.get("nom", ""), size=10, color="#E6FFFFFF",
                                  max_lines=1, overflow=ft.TextOverflow.ELLIPSIS))
        for d in details:
            textes.append(ft.Text(d, size=11, color="#FFFFFF",
                                  max_lines=1, overflow=ft.TextOverflow.ELLIPSIS))

        return ft.Container(
            expand=True, border_radius=10, padding=8, bgcolor=self._couleur(s["module_id"]),
            on_click=lambda e, seance=s: self.on_clic(seance),
            content=ft.Column(spacing=1, tight=True, controls=textes),
        )

    def _construire_legende(self):
        """Petites pastilles : une par module présent dans la vue."""
        ids = sorted({s["module_id"] for s in self.seances}, key=lambda i: self.position_module.get(i, 0))
        pastilles = [
            ft.Container(
                bgcolor=self._couleur(i), border_radius=20,
                padding=ft.Padding.symmetric(horizontal=12, vertical=4),
                content=ft.Text(self.modules.get(i, {}).get("nom", i), size=12, color="#FFFFFF"))
            for i in ids
        ]
        return ft.Row(wrap=True, spacing=8, run_spacing=8, controls=pastilles)

    def _construire_avertissements(self):
        messages = []
        if self.nb_conflits:
            messages.append(f"{self.nb_conflits} créneau(x) en conflit (encadré(s) en rouge)")
        if self.nb_hors_creneau:
            messages.append(f"{self.nb_hors_creneau} séance(s) hors des créneaux définis (non affichée(s))")
        if not messages:
            return None
        return ft.Container(
            border_radius=10, padding=12, bgcolor=ft.Colors.SECONDARY_CONTAINER,
            content=ft.Row(spacing=10, controls=[
                ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.ERROR),
                ft.Text(" • ".join(messages), color=ft.Colors.ON_SECONDARY_CONTAINER),
            ]),
        )

    # ---------- détails d'une séance ----------
    def afficher_details(self, s):
        module = self.modules.get(s["module_id"], {})
        lignes = [
            ("Module", module.get("nom", s["module_id"])),
            ("Type", s["type"]),
            ("Jour", s["jour"]),
            ("Horaire", f"{s['heure_debut']} - {s['heure_fin']}"),
            ("Salle", self._nom_salle(s)),
            ("Enseignant", self._nom_enseignant(s)),
            ("Groupe", self._nom_groupe(s)),
        ]
        if s.get("materiel_mobile"):
            lignes.append(("Matériel mobile", ", ".join(s["materiel_mobile"])))
        contenu = ft.Column(tight=True, spacing=8, width=380, controls=[
            ft.Row(controls=[
                ft.Text(f"{nom} :", color=ft.Colors.ON_SURFACE_VARIANT, width=100),
                ft.Text(valeur, weight=ft.FontWeight.BOLD, expand=True),
            ]) for nom, valeur in lignes
        ])
        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text("Détails de la séance"), content=contenu,
            actions=[ft.TextButton("Fermer", on_click=lambda e: self.page.pop_dialog())],
        ))


class VueEmploiDuTemps:
    """
    Grille + filtres. Utilisable partout :
      - admin      : VueEmploiDuTemps(page)                              (3 modes au choix)
      - enseignant : VueEmploiDuTemps(page, fixe=("enseignant", "U002")) (pas de filtre affiché)
      - étudiant   : VueEmploiDuTemps(page, fixe=("groupe", "G001"))
    """
    # mode -> (libellé, clé dans la séance, fichier des valeurs possibles)
    MODES = {
        "groupe": ("Groupe", "groupe_id", "groupes.json"),
        "enseignant": ("Enseignant", "prof_id", "utilisateurs.json"),
        "salle": ("Salle", "salle_id", "salles.json"),
    }

    def __init__(self, page, modes=("groupe", "enseignant", "salle"), fixe=None, seances=None, reference=None):
        self.page = page
        self.fixe = fixe
        self.reference = lundi_de_semaine(reference)
        self.date_semaine = ft.TextField(label="Semaine (AAAA-MM-JJ)", value=self.reference.isoformat(),
                                         width=205, on_submit=self._changer_semaine)
        self.seances_source = seances   # liste fournie (ex : rapport de génération) ; sinon, le fichier JSON
        self.mode = fixe[0] if fixe else modes[0]
        self.valeur = fixe[1] if fixe else None
        self.grille = GrilleEmploiDuTemps(page, vue=self.mode)

        self.filtres = None
        if not fixe:
            self.dd_mode = ft.Dropdown(
                label="Afficher par", width=200, value=self.mode, border_radius=theme.RAYON,
                options=[ft.DropdownOption(key=m, text=self.MODES[m][0]) for m in modes],
                on_select=self._changer_mode,
            )
            self.dd_valeur = ft.Dropdown(width=340, border_radius=theme.RAYON,
                                         on_select=self._changer_valeur)
            self._remplir_valeurs(maj=False)
            self.filtres = ft.Row(controls=[self.dd_mode, self.dd_valeur], spacing=12)
        self._actualiser(maj=False)

    def _options_valeurs(self):
        """Liste (id, libellé) des éléments proposés dans le 2e menu déroulant."""
        _, _, fichier = self.MODES[self.mode]
        elements = charger_json(fichier)
        if self.mode == "enseignant":
            return [(u["id"], u["nom"]) for u in elements if u["role"] == "prof"]
        return [(e["id"], e["nom"]) for e in elements]

    def _remplir_valeurs(self, maj=True):
        options = self._options_valeurs()
        self.dd_valeur.label = self.MODES[self.mode][0]
        self.dd_valeur.options = [ft.DropdownOption(key=k, text=t) for k, t in options]
        self.valeur = options[0][0] if options else None
        self.dd_valeur.value = self.valeur
        if maj:
            self.dd_valeur.update()

    def _changer_mode(self, e):
        self.mode = self.dd_mode.value
        self._remplir_valeurs()
        self._actualiser()

    def _changer_valeur(self, e):
        self.valeur = self.dd_valeur.value
        self._actualiser()

    def _actualiser(self, maj=True):
        cle = self.MODES[self.mode][1]
        source = self.seances_source if self.seances_source is not None else planning_affiche(self.reference)
        seances = [s for s in source if s.get(cle) == self.valeur]
        self.grille.mettre_a_jour(seances, vue=self.mode, maj=maj)

    def _changer_semaine(self, e):
        try:
            self.reference = lundi_de_semaine(date.fromisoformat((self.date_semaine.value or "").strip()))
        except ValueError:
            self.date_semaine.error = "Date invalide (AAAA-MM-JJ)"
            self.date_semaine.update()
            return
        self.date_semaine.error = None
        self.date_semaine.value = self.reference.isoformat()
        self.date_semaine.update()
        self._actualiser()

    def construire(self, defilement=True):
        controles = [self.filtres] if self.filtres else []
        if self.seances_source is None:
            controles.append(ft.Row([self.date_semaine,
                ft.OutlinedButton("Afficher la semaine", on_click=self._changer_semaine)]))
        controles.append(self.grille.construire())
        if not defilement:
            return ft.Column(spacing=18, controls=controles)
        return ft.Container(
            expand=True, padding=ft.Padding.only(top=12),      # évite que le libellé des listes soit rogné
            content=ft.Column(expand=True, spacing=18, scroll=ft.ScrollMode.AUTO, controls=controles))

    def actualiser(self):
        """Recharge les données et redessine la grille (ex : bouton « Actualiser »)."""
        self._actualiser()

    def actualiser_si_modifie(self):
        cle = self.MODES[self.mode][1]
        seances = [s for s in planning_affiche(self.reference) if s.get(cle) == self.valeur]
        if seances != self.grille.seances:
            self.grille.mettre_a_jour(seances, vue=self.mode)

    def donnees_export(self):
        """(titre, séances) de la vue actuellement affichée : sert aux exports PDF/Excel/image."""
        libelle = next((t for k, t in self._options_valeurs() if k == self.valeur), self.valeur)
        return f"Emploi du temps — {self.MODES[self.mode][0]} : {libelle} — {self.reference.isoformat()}", self.grille.seances


def barre_export(page, vue):
    """Trois boutons (PDF, Excel, Image) qui exportent la vue affichée dans le dossier exports/."""
    def exporter(format_):
        titre, seances = vue.donnees_export()
        if not seances:
            notifier(page, "Rien à exporter : cet emploi du temps est vide", "avertissement")
            return
        try:
            chemin = export.exporter(format_, titre, seances)
        except Exception as erreur:                 # bibliothèque manquante, fichier ouvert ailleurs...
            notifier(page, f"Export impossible : {erreur}", "erreur")
            return
        notifier(page, f"Exporté : {os.path.relpath(chemin, os.path.dirname(export.DOSSIER_EXPORTS))}", "succes")
        try:
            export.ouvrir_fichier(chemin)
        except Exception:
            pass                                    # l'ouverture automatique est un bonus

    formats = [("PDF", ft.Icons.PICTURE_AS_PDF, "pdf"), ("Excel", ft.Icons.TABLE_CHART, "excel"),
               ("Image", ft.Icons.IMAGE_OUTLINED, "image")]
    return ft.Row(spacing=8, controls=[
        ft.OutlinedButton(nom, icon=icone, height=44, on_click=lambda e, f=fmt: exporter(f))
        for nom, icone, fmt in formats])