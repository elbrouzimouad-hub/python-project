# -*- coding: utf-8 -*-
"""Gestion centralisée des fichiers JSON — Membre 3."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


class JSONManager:
    """Centralise la lecture et l'écriture des fichiers JSON du projet.

    Tous les fichiers gérés doivent contenir une liste de dictionnaires.
    Chaque dictionnaire doit posséder un identifiant ``id`` unique.
    """

    def __init__(self, dossier_donnees: str = "data") -> None:
        racine_projet = Path(__file__).resolve().parent.parent
        self.dossier_donnees = (racine_projet / dossier_donnees).resolve()
        self.dossier_donnees.mkdir(parents=True, exist_ok=True)

    def _chemin_fichier(self, nom_fichier: str) -> Path:
        """Construit un chemin sûr vers un fichier JSON du dossier de données."""
        if not isinstance(nom_fichier, str) or not nom_fichier.strip():
            raise TypeError("Le nom du fichier doit être une chaîne non vide.")
        if Path(nom_fichier).name != nom_fichier or not nom_fichier.endswith(".json"):
            raise ValueError("Indiquez uniquement un nom de fichier avec l'extension .json.")
        return self.dossier_donnees / nom_fichier

    @staticmethod
    def _valider_liste(donnees: Any) -> None:
        if not isinstance(donnees, list):
            raise TypeError("Les données JSON doivent être une liste.")
        if not all(isinstance(element, dict) for element in donnees):
            raise TypeError("Chaque élément de la liste doit être un dictionnaire.")

    @staticmethod
    def _valider_identifiants(donnees: List[Dict[str, Any]]) -> None:
        identifiants = []
        for element in donnees:
            identifiant = element.get("id")
            if identifiant is None or identifiant == "":
                raise ValueError("Chaque élément doit posséder un ID non vide.")
            identifiants.append(identifiant)
        if len(identifiants) != len(set(identifiants)):
            raise ValueError("Les identifiants (ID) doivent être uniques.")

    # Noms explicitement demandés dans la fiche de tâche.
    def charger_json(self, nom_fichier: str) -> List[Dict[str, Any]]:
        """Lit un fichier JSON et retourne sa liste de dictionnaires.

        Un fichier inexistant est considéré comme une liste vide.
        Un JSON mal formé ou dont la racine n'est pas une liste déclenche ValueError.
        """
        chemin = self._chemin_fichier(nom_fichier)
        if not chemin.exists():
            return []
        try:
            with chemin.open("r", encoding="utf-8") as fichier:
                donnees = json.load(fichier)
        except json.JSONDecodeError as erreur:
            raise ValueError(f"Le fichier {nom_fichier} contient un JSON invalide.") from erreur
        self._valider_liste(donnees)
        self._valider_identifiants(donnees)
        return donnees

    def sauvegarder_json(self, nom_fichier: str, donnees: List[Dict[str, Any]]) -> bool:
        """Enregistre une liste de dictionnaires; retourne True si réussi."""
        chemin = self._chemin_fichier(nom_fichier)
        try:
            self._valider_liste(donnees)
            self._valider_identifiants(donnees)
        except (TypeError, ValueError):
            return False
        fichier_temporaire = chemin.with_name(chemin.name + ".tmp")
        try:
            with fichier_temporaire.open("w", encoding="utf-8") as fichier:
                json.dump(donnees, fichier, ensure_ascii=False, indent=4)
                fichier.write("\n")
            fichier_temporaire.replace(chemin)
            return True
        except (OSError, TypeError, ValueError):
            try:
                fichier_temporaire.unlink(missing_ok=True)
            except OSError:
                pass
            return False

    def ajouter_element(self, nom_fichier: str, nouvel_element: Dict[str, Any]) -> bool:
        """Ajoute un élément si son dictionnaire et son ID sont valides et uniques."""
        if not isinstance(nouvel_element, dict):
            raise TypeError("Le nouvel élément doit être un dictionnaire.")
        identifiant = nouvel_element.get("id")
        if identifiant is None or identifiant == "":
            raise ValueError("Le nouvel élément doit posséder un ID non vide.")
        donnees = self.charger_json(nom_fichier)
        if any(element.get("id") == identifiant for element in donnees):
            raise ValueError(f"L'ID {identifiant!r} existe déjà dans {nom_fichier}.")
        donnees.append(nouvel_element)
        return self.sauvegarder_json(nom_fichier, donnees)

    def modifier_element(self, nom_fichier: str, id: Any, nouvel_element: Dict[str, Any]) -> bool:
        """Met à jour les champs d'un élément sans changer son ID."""
        if not isinstance(nouvel_element, dict):
            raise TypeError("Les nouvelles données doivent être un dictionnaire.")
        if "id" in nouvel_element and nouvel_element["id"] != id:
            raise ValueError("La modification ne peut pas changer l'ID de l'élément.")
        donnees = self.charger_json(nom_fichier)
        for index, element in enumerate(donnees):
            if element.get("id") == id:
                element_modifie = element.copy()
                element_modifie.update(nouvel_element)
                element_modifie["id"] = id
                donnees[index] = element_modifie
                return self.sauvegarder_json(nom_fichier, donnees)
        return False

    def supprimer_element(self, nom_fichier: str, id: Any) -> bool:
        """Supprime l'élément correspondant à l'ID; False s'il est introuvable."""
        donnees = self.charger_json(nom_fichier)
        nouvelles_donnees = [element for element in donnees if element.get("id") != id]
        if len(nouvelles_donnees) == len(donnees):
            return False
        return self.sauvegarder_json(nom_fichier, nouvelles_donnees)

    def rechercher_par_id(self, nom_fichier: str, id: Any) -> Optional[Dict[str, Any]]:
        """Retourne l'élément trouvé ou None."""
        for element in self.charger_json(nom_fichier):
            if element.get("id") == id:
                return element
        return None

    # Alias conformes aux noms abrégés du Contrat d'Intégration.
    def charger(self, nom_fichier: str) -> List[Dict[str, Any]]:
        return self.charger_json(nom_fichier)

    def sauvegarder(self, nom_fichier: str, donnees: List[Dict[str, Any]]) -> bool:
        return self.sauvegarder_json(nom_fichier, donnees)

    def ajouter(self, nom_fichier: str, nouvel_element: Dict[str, Any]) -> bool:
        return self.ajouter_element(nom_fichier, nouvel_element)

    def modifier(self, nom_fichier: str, id: Any, nouvel_element: Dict[str, Any]) -> bool:
        return self.modifier_element(nom_fichier, id, nouvel_element)

    def supprimer(self, nom_fichier: str, id: Any) -> bool:
        return self.supprimer_element(nom_fichier, id)
