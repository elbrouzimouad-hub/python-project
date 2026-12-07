"""Sauvegarde cohérente des collections JSON d'un seul établissement."""
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED


def sauvegarder_espace(espace, destination):
    dossier = Path(destination) / espace.identifiant
    dossier.mkdir(parents=True, exist_ok=True)
    nom = f"{espace.identifiant}_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}.zip"
    with NamedTemporaryFile(dir=dossier, suffix=".tmp", delete=False) as fichier:
        temporaire = Path(fichier.name)
    try:
        with espace.verrou, ZipFile(temporaire, "w", ZIP_DEFLATED) as archive:
            for source in sorted(espace.gestion.dossier_donnees.glob("*.json")):
                espace.gestion.charger(source.name)
                archive.write(source, source.name)
        with ZipFile(temporaire) as archive:
            if archive.testzip() is not None:
                raise OSError("La vérification de la sauvegarde a échoué.")
        cible = dossier / nom
        temporaire.replace(cible)
        return cible
    finally:
        temporaire.unlink(missing_ok=True)
