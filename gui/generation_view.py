# -*- coding: utf-8 -*-
"""Génération, contrôle et confirmation du planning depuis l'espace administrateur."""
from datetime import date
import flet as ft

from gui import theme
from gui.components import titre_page, carte_stat, confirmer, notifier
from gui.donnees import (analyser_planning, charger_json, enregistrer_planning,
                         generer_emploi_du_temps, lundi_de_semaine, moteur_du_planning, moteur_semaine, seances_affichees)
from gui.grille_edt import VueEmploiDuTemps


def _normaliser(rapport, reference=None):
    """Prépare les cartes et conserve le planning brut du contrat pour la sauvegarde."""
    affectations = charger_json("affectations.json")
    par_id = {a["id"]: a for a in affectations}
    conflits = []
    for tentative in rapport["conflits"]:
        identifiant = tentative["seance_id"]
        seance = par_id.get(identifiant, {})
        ligne = {**tentative, "groupe_id": seance.get("groupe_id", "")}
        conflits.append({"type": tentative["raison"],
                         "details": f"Tentative écartée pour {identifiant} · {tentative['jour']} · {tentative['creneau']}",
                         "seances": seances_affichees([ligne], affectations)})
    attributions = moteur_semaine(reference).repartir_materiel(rapport["planning"], charger_json("salles.json"))
    return {"planning": rapport["planning"],
            "emploi_du_temps": seances_affichees(rapport["planning"], affectations, attributions),
            "conflits": conflits,
            "non_planifiees": [{"seance": par_id.get(n["seance_id"], {}), "raison": n["raison"]}
                               for n in rapport["non_places"]]}


class PageGeneration:
    def __init__(self, page, on_voir_emploi_du_temps):
        self.page = page
        self.on_voir = on_voir_emploi_du_temps
        self.rapport = None
        self.reference_rapport = None
        self.date_semaine = ft.TextField(
            label="Semaine à planifier (une date AAAA-MM-JJ)",
            value=lundi_de_semaine().isoformat(), width=330, border_radius=theme.RAYON)

        self.bouton_generer = ft.Button(
            "Lancer la génération", icon=ft.Icons.AUTO_AWESOME, height=48,
            bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY, on_click=self.lancer)
        self.bouton_analyser = ft.OutlinedButton(
            "Analyser l'emploi du temps actuel", icon=ft.Icons.FACT_CHECK_OUTLINED, height=48,
            on_click=self.analyser)
        self.statut = ft.Container()                    # zone « génération en cours »
        self.resultat = ft.Container(content=self._etat_initial())

    # ---------- état de l'écran ----------
    def _etat_initial(self):
        return ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10,
            controls=[
                ft.Icon(ft.Icons.AUTO_AWESOME, size=64, color=ft.Colors.OUTLINE),
                ft.Text("Aucune génération lancée", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Le générateur place les séances en respectant les salles, les enseignants et les groupes.",
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ])

    def _verrouiller(self, actif, message=""):
        """Pendant le calcul : boutons désactivés + indicateur de progression."""
        self.bouton_generer.disabled = actif
        self.bouton_analyser.disabled = actif
        self.statut.content = ft.Row(spacing=12, controls=[
            ft.ProgressRing(width=22, height=22, stroke_width=3),
            ft.Text(message, color=ft.Colors.ON_SURFACE_VARIANT),
        ]) if actif else None
        self.page.update()

    # ---------- actions ----------
    def _semaine_choisie(self):
        try:
            reference = date.fromisoformat((self.date_semaine.value or "").strip())
        except ValueError:
            self.date_semaine.error = "Date attendue au format AAAA-MM-JJ"
            self.page.update()
            return None
        self.date_semaine.error = None
        return lundi_de_semaine(reference)

    def lancer(self, e):
        semaine = self._semaine_choisie()
        if semaine:
            self._verrouiller(True, "Génération en cours...")
            self.page.run_thread(self._executer_generation, semaine)

    def _executer_generation(self, semaine):
        try:
            rapport = _normaliser(generer_emploi_du_temps(semaine), semaine)
        except (OSError, ValueError, KeyError, TypeError) as erreur:
            notifier(self.page, f"Erreur de génération : {erreur}", "erreur")
            return
        finally:
            self._verrouiller(False)
        self.reference_rapport = semaine
        self._afficher_rapport(rapport, enregistrable=True)

    def analyser(self, e):
        semaine = self._semaine_choisie()
        if not semaine:
            return
        moteur = moteur_du_planning(semaine)
        rapport = {"emploi_du_temps": seances_affichees(moteur.planning, moteur.affectations.values(), moteur.attributions),
                   "conflits": analyser_planning(moteur.planning, semaine, moteur.attributions), "non_planifiees": []}
        self._afficher_rapport(rapport, enregistrable=False)

    def enregistrer(self, e):
        confirmer(self.page, f"Publier cet emploi du temps pour la semaine du {self.reference_rapport} ?",
                  self._enregistrer_confirme, titre="Enregistrer l'emploi du temps",
                  texte_bouton="Enregistrer")

    def _enregistrer_confirme(self):
        if not enregistrer_planning(self.rapport["planning"], self.reference_rapport):
            notifier(self.page, "Enregistrement impossible. Vérifiez les contraintes et régénérez le planning.", "erreur")
            return
        notifier(self.page, "Emploi du temps enregistré", "succes")
        self.on_voir(self.reference_rapport)

    # ---------- affichage du rapport ----------
    def _afficher_rapport(self, rapport, enregistrable):
        self.rapport = rapport
        seances, conflits, non_planifiees = (rapport["emploi_du_temps"], rapport["conflits"],
                                             rapport["non_planifiees"])
        libelle_conflits = "Tentatives écartées" if enregistrable else "Conflits"
        resume = [
            carte_stat("Séances planifiées", len(seances), ft.Icons.EVENT_AVAILABLE_OUTLINED),
            carte_stat(libelle_conflits, len(conflits), ft.Icons.WARNING_AMBER_ROUNDED),
            carte_stat("Non planifiées", len(non_planifiees), ft.Icons.BLOCK),
        ]
        if enregistrable and seances:
            resume.append(ft.Button("Enregistrer cet emploi du temps", icon=ft.Icons.SAVE_OUTLINED,
                                    height=48, bgcolor=ft.Colors.PRIMARY, color=ft.Colors.ON_PRIMARY,
                                    on_click=self.enregistrer))
        vues = [VueEmploiDuTemps(self.page, seances=seances).construire(defilement=False),
                self._onglet_conflits(conflits), self._onglet_non_planifiees(non_planifiees)]
        contenu = ft.Container(content=vues[0])

        def changer_onglet(e):
            contenu.content = vues[e.control.selected_index]
            contenu.update()

        onglets = ft.Tabs(length=3, on_change=changer_onglet, content=ft.TabBar(tabs=[
            ft.Tab(label=f"Emploi du temps ({len(seances)})"),
            ft.Tab(label=f"{libelle_conflits} ({len(conflits)})"),
            ft.Tab(label=f"Non planifiées ({len(non_planifiees)})"),
        ]))
        self.resultat.content = ft.Column(spacing=16, controls=[
            ft.Row(wrap=True, spacing=16, run_spacing=12,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=resume),
            onglets, contenu,
        ])
        self.resultat.update()

    def _message_vide(self, icone, texte):
        return ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10,
            controls=[ft.Icon(icone, size=56, color=theme.SUCCES),
                      ft.Text(texte, size=18, weight=ft.FontWeight.BOLD)])

    def _carte(self, icone, titre, sous_titre, couleur_sous_titre, on_click=None):
        return ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER, border_radius=theme.RAYON, padding=16,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT), on_click=on_click,
            content=ft.Row(spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(icone, color=ft.Colors.ERROR, size=28),
                ft.Column(spacing=2, tight=True, expand=True, controls=[
                    ft.Text(titre, weight=ft.FontWeight.BOLD),
                    ft.Text(sous_titre, color=couleur_sous_titre, size=13)]),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.OUTLINE) if on_click else ft.Container(),
            ]))

    def _onglet_conflits(self, conflits):
        if not conflits:
            return self._message_vide(ft.Icons.CHECK_CIRCLE_OUTLINE, "Aucun conflit détecté")
        return ft.Column(spacing=8, controls=[
            self._carte(ft.Icons.WARNING_AMBER_ROUNDED, f"Conflit : {c['type']}", c["details"],
                        ft.Colors.ON_SURFACE_VARIANT, on_click=lambda e, c=c: self._details_conflit(c))
            for c in conflits])

    def _onglet_non_planifiees(self, non_planifiees):
        if not non_planifiees:
            return self._message_vide(ft.Icons.CHECK_CIRCLE_OUTLINE, "Toutes les séances ont été planifiées")
        modules = {m["id"]: m["nom"] for m in charger_json("modules.json")}
        groupes = {g["id"]: g["nom"] for g in charger_json("groupes.json")}
        cartes = []
        for n in non_planifiees:
            s = n["seance"]
            titre = (f"{modules.get(s.get('module_id'), s.get('module_id'))} — {s.get('type')} — "
                     f"{groupes.get(s.get('groupe_id'), s.get('groupe_id'))}")
            cartes.append(self._carte(ft.Icons.BLOCK, titre, "Raison : " + n["raison"], ft.Colors.ERROR))
        return ft.Column(spacing=8, controls=cartes)

    def _resume_seance(self, s):
        modules = {m["id"]: m["nom"] for m in charger_json("modules.json")}
        salles = {x["id"]: x["nom"] for x in charger_json("salles.json")}
        groupes = {g["id"]: g["nom"] for g in charger_json("groupes.json")}
        users = {u["id"]: u["nom"] for u in charger_json("utilisateurs.json")}
        return (f"{modules.get(s['module_id'], s['module_id'])} ({s['type']}) — {s['jour']} "
                f"{s['heure_debut']}-{s['heure_fin']} — salle {salles.get(s['salle_id'], s['salle_id'])} — "
                f"{users.get(s['prof_id'], s['prof_id'])} — groupe "
                f"{groupes.get(s['groupe_id'], s['groupe_id'])}")

    def _details_conflit(self, conflit):
        """Fenêtre listant les séances concernées par le conflit cliqué."""
        contenu = ft.Column(tight=True, spacing=10, width=520, controls=[
            ft.Text(conflit["details"], color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text("Séances concernées :", weight=ft.FontWeight.BOLD),
            *[ft.Text("• " + self._resume_seance(s)) for s in conflit["seances"]],
        ])
        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"Conflit : {conflit['type']}"), content=contenu,
            actions=[ft.TextButton("Fermer", on_click=lambda e: self.page.pop_dialog())]))

    def construire(self):
        return ft.Column(
            expand=True, scroll=ft.ScrollMode.AUTO, spacing=18,
            controls=[
                titre_page("Génération automatique",
                           "Planifiez les séances à partir des affectations pédagogiques"),
                self.date_semaine,
                ft.Row(spacing=12, controls=[self.bouton_generer, self.bouton_analyser]),
                self.statut,
                self.resultat,
            ])