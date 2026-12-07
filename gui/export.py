# -*- coding: utf-8 -*-
"""
export.py : export d'un emploi du temps en PDF, Excel ou image (AUCUN widget).
Les fichiers sont créés dans le dossier « exports/ » à la racine du projet.
Bibliothèques : reportlab (PDF), openpyxl (Excel), pillow (image).  pip install reportlab openpyxl pillow
"""
import datetime
import os
import re
import subprocess
import sys
from xml.sax.saxutils import escape

from gui.session_etablissement import espace_actif
from config import JOURS
from gui.donnees import horaires
from gui import theme
from gui.donnees import charger_json

DOSSIER_EXPORTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "exports")


# ---------------------------------------------------------------------
# Préparation des données (commune aux 3 formats)
# ---------------------------------------------------------------------
class _Donnees:
    def __init__(self, seances):
        modules = charger_json("modules.json")
        self.modules = {m["id"]: m for m in modules}
        self.position = {m["id"]: i for i, m in enumerate(modules)}
        self.salles = {s["id"]: s["nom"] for s in charger_json("salles.json")}
        self.groupes = {g["id"]: g["nom"] for g in charger_json("groupes.json")}
        self.users = {u["id"]: u["nom"] for u in charger_json("utilisateurs.json")}
        self.cases = {}
        for s in seances:
            self.cases.setdefault((s["jour"], s["heure_debut"]), []).append(s)

    def couleur(self, module_id):
        return theme.COULEURS_MODULES[self.position.get(module_id, 0) % len(theme.COULEURS_MODULES)]

    def lignes(self, s):
        """Les 3 lignes de texte d'une séance."""
        module = self.modules.get(s["module_id"], {})
        return (f"{module.get('code', s['module_id'])} ({s['type']})",
                self.salles.get(s["salle_id"], s["salle_id"]),
                f"{self.users.get(s['prof_id'], s['prof_id'])} · "
                f"{self.groupes.get(s['groupe_id'], s['groupe_id'])}")


def _nom_fichier(titre, extension):
    base = re.sub(r"[^A-Za-z0-9]+", "_", titre.encode("ascii", "ignore").decode()).strip("_") or "emploi_du_temps"
    dossier = os.path.join(DOSSIER_EXPORTS, espace_actif().identifiant)
    os.makedirs(dossier, exist_ok=True)
    return os.path.join(dossier, f"{base}_{datetime.date.today().isoformat()}.{extension}")


def _hex(couleur):
    return couleur.lstrip("#")


# ---------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------
def exporter_pdf(titre, seances):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError:
        raise RuntimeError("Module manquant : installez-le avec  pip install reportlab")

    d = _Donnees(seances)
    chemin = _nom_fichier(titre, "pdf")
    doc = SimpleDocTemplate(chemin, pagesize=landscape(A4), leftMargin=24, rightMargin=24,
                            topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    petit = ParagraphStyle("petit", parent=styles["Normal"], fontSize=8, leading=10, textColor=colors.white)
    entete = ParagraphStyle("entete", parent=styles["Normal"], fontSize=10, leading=12,
                            alignment=1, fontName="Helvetica-Bold", textColor=colors.white)
    horaire = ParagraphStyle("horaire", parent=styles["Normal"], fontSize=9, leading=11, alignment=1)

    donnees = [[Paragraph("Horaires", entete)] + [Paragraph(j, entete) for j in JOURS]]
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(theme.BORDEAUX)),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BBBBBB")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    for i, (debut, fin) in enumerate(horaires(), start=1):
        ligne = [Paragraph(f"<b>{debut}</b><br/>{fin}", horaire)]
        for j, jour in enumerate(JOURS, start=1):
            seances_case = d.cases.get((jour, debut), [])
            textes = []
            for s in seances_case:
                l1, l2, l3 = d.lignes(s)
                textes.append(f"<b>{escape(l1)}</b><br/>{escape(l2)}<br/>{escape(l3)}")
            ligne.append(Paragraph("<br/><br/>".join(textes), petit))
            if len(seances_case) == 1:
                style.append(("BACKGROUND", (j, i), (j, i), colors.HexColor(d.couleur(seances_case[0]["module_id"]))))
            elif len(seances_case) > 1:       # conflit : fond rouge
                style.append(("BACKGROUND", (j, i), (j, i), colors.HexColor(theme.ERREUR)))
        donnees.append(ligne)

    largeur = landscape(A4)[0] - 48
    table = Table(donnees, colWidths=[60] + [(largeur - 60) / len(JOURS)] * len(JOURS),
                  rowHeights=[24] + [78] * len(horaires()))
    table.setStyle(TableStyle(style))
    doc.build([
        Paragraph(f"<b>{escape(espace_actif().nom)}</b>", styles["Title"]),
        Paragraph(escape(titre), styles["Heading2"]),
        Spacer(1, 8), table, Spacer(1, 8),
        Paragraph(f"Généré le {datetime.date.today().strftime('%d/%m/%Y')}", styles["Italic"]),
    ])
    return chemin


# ---------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------
def exporter_excel(titre, seances):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
    except ImportError:
        raise RuntimeError("Module manquant : installez-le avec  pip install openpyxl")

    d = _Donnees(seances)
    wb = Workbook()
    ws = wb.active
    ws.title = "Emploi du temps"
    centre = Alignment(horizontal="center", vertical="center", wrap_text=True)
    blanc_gras = Font(bold=True, color="FFFFFF")

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(JOURS) + 1)
    ws["A1"] = f"{espace_actif().nom} — {titre}"
    ws["A1"].font = Font(bold=True, size=14)
    for col, nom in enumerate(["Horaires"] + JOURS, start=1):
        cellule = ws.cell(row=3, column=col, value=nom)
        cellule.font, cellule.alignment = blanc_gras, centre
        cellule.fill = PatternFill("solid", fgColor=_hex(theme.BORDEAUX))
    for i, (debut, fin) in enumerate(horaires()):
        ligne = 4 + i
        ws.row_dimensions[ligne].height = 70
        horaire = ws.cell(row=ligne, column=1, value=f"{debut}\n{fin}")
        horaire.alignment, horaire.font = centre, Font(bold=True)
        for j, jour in enumerate(JOURS, start=2):
            seances_case = d.cases.get((jour, debut), [])
            cellule = ws.cell(row=ligne, column=j)
            cellule.value = "\n\n".join("\n".join(d.lignes(s)) for s in seances_case) or None
            cellule.alignment = centre
            if seances_case:
                couleur = d.couleur(seances_case[0]["module_id"]) if len(seances_case) == 1 else theme.ERREUR
                cellule.fill = PatternFill("solid", fgColor=_hex(couleur))
                cellule.font = Font(color="FFFFFF", size=9)
    ws.column_dimensions["A"].width = 12
    for j in range(2, len(JOURS) + 2):
        ws.column_dimensions[ws.cell(row=3, column=j).column_letter].width = 26

    # 2e feuille : liste à plat (pratique pour filtrer dans Excel)
    liste = wb.create_sheet("Séances")
    liste.append(["ID", "Module", "Type", "Jour", "Début", "Fin", "Salle", "Enseignant", "Groupe"])
    for cellule in liste[1]:
        cellule.font = blanc_gras
        cellule.fill = PatternFill("solid", fgColor=_hex(theme.BORDEAUX))
    for s in sorted(seances, key=lambda x: (JOURS.index(x["jour"]) if x["jour"] in JOURS else 99, x["heure_debut"])):
        liste.append([s["id"], d.modules.get(s["module_id"], {}).get("nom", s["module_id"]), s["type"],
                      s["jour"], s["heure_debut"], s["heure_fin"], d.salles.get(s["salle_id"], s["salle_id"]),
                      d.users.get(s["prof_id"], s["prof_id"]), d.groupes.get(s["groupe_id"], s["groupe_id"])])
    for lettre, largeur in zip("ABCDEFGHI", (8, 34, 8, 12, 8, 8, 18, 20, 12)):
        liste.column_dimensions[lettre].width = largeur

    chemin = _nom_fichier(titre, "xlsx")
    wb.save(chemin)
    return chemin


# ---------------------------------------------------------------------
# Image (PNG)
# ---------------------------------------------------------------------
def _police(taille, gras=False):
    from PIL import ImageFont
    candidats = (["arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"] if gras
                 else ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"])
    for nom in candidats:
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            continue
    return ImageFont.load_default(size=taille)


def exporter_image(titre, seances):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        raise RuntimeError("Module manquant : installez-le avec  pip install pillow")

    d = _Donnees(seances)
    col_horaire, col, ligne_h, haut, marge = 110, 250, 150, 130, 30
    largeur = marge * 2 + col_horaire + col * len(JOURS)
    hauteur = haut + 50 + ligne_h * len(horaires()) + marge
    image = Image.new("RGB", (largeur, hauteur), "white")
    g = ImageDraw.Draw(image)

    g.text((marge, 22), espace_actif().nom, fill=theme.BORDEAUX, font=_police(30, True))
    g.text((marge, 70), titre, fill="#333333", font=_police(24))
    for j, jour in enumerate(JOURS):
        x = marge + col_horaire + j * col
        g.rounded_rectangle((x + 3, haut, x + col - 3, haut + 44), 8, fill=theme.BORDEAUX)
        g.text((x + col / 2, haut + 22), jour, fill="white", font=_police(20, True), anchor="mm")
    for i, (debut, fin) in enumerate(horaires()):
        y = haut + 50 + i * ligne_h
        g.text((marge + col_horaire / 2, y + ligne_h / 2 - 14), debut, fill="#222222", font=_police(20, True), anchor="mm")
        g.text((marge + col_horaire / 2, y + ligne_h / 2 + 14), fin, fill="#666666", font=_police(17), anchor="mm")
        for j, jour in enumerate(JOURS):
            x = marge + col_horaire + j * col
            seances_case = d.cases.get((jour, debut), [])
            zone = (x + 3, y + 3, x + col - 3, y + ligne_h - 3)
            if not seances_case:
                g.rounded_rectangle(zone, 10, outline="#CCCCCC", width=1)
                continue
            fond = d.couleur(seances_case[0]["module_id"]) if len(seances_case) == 1 else theme.ERREUR
            g.rounded_rectangle(zone, 10, fill=fond)
            hauteur_bloc = (ligne_h - 6) / len(seances_case)
            for k, s in enumerate(seances_case):
                l1, l2, l3 = d.lignes(s)
                ty = y + 12 + k * hauteur_bloc
                g.text((x + 14, ty), l1, fill="white", font=_police(19, True))
                if len(seances_case) == 1:
                    g.text((x + 14, ty + 32), l2, fill="white", font=_police(17))
                    g.text((x + 14, ty + 60), l3, fill="white", font=_police(15))
                else:
                    g.text((x + 14, ty + 24), l2, fill="white", font=_police(15))
    g.text((marge, hauteur - 24), f"Généré le {datetime.date.today().strftime('%d/%m/%Y')}",
           fill="#888888", font=_police(15))
    chemin = _nom_fichier(titre, "png")
    image.save(chemin)
    return chemin


# ---------------------------------------------------------------------
# Point d'entrée + ouverture du fichier
# ---------------------------------------------------------------------
FORMATS = {"pdf": exporter_pdf, "excel": exporter_excel, "image": exporter_image}


def exporter(format_, titre, seances):
    """Exporte et retourne le chemin du fichier créé."""
    return FORMATS[format_](titre, seances)


def ouvrir_fichier(chemin):
    """Ouvre le fichier avec l'application par défaut du système."""
    if sys.platform.startswith("win"):
        os.startfile(chemin)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", chemin])
    else:
        subprocess.Popen(["xdg-open", chemin])