"""
Classe Salle.
Correspond au fichier JSON : data/salles.json
"""

from models.constants import TYPES_SALLES


class Salle:
    """Représente une salle de cours, salle TP ou amphithéâtre."""

    def __init__(self, id, nom: str, capacite: int, type: str, equipements=None):
        self.id = id
        self.nom = nom
        self.capacite = capacite
        self.type = type
        self.equipements = equipements if equipements is not None else []

    # --- Getters & Setters ---
    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la salle ne peut pas être vide.")
        self._id = valeur

    @property
    def nom(self) -> str:
        return self._nom

    @nom.setter
    def nom(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("Le nom de la salle doit être une chaîne non vide.")
        self._nom = valeur.strip()

    @property
    def capacite(self) -> int:
        return self._capacite

    @capacite.setter
    def capacite(self, valeur: int):
        if not isinstance(valeur, int) or isinstance(valeur, bool) or valeur <= 0:
            raise ValueError("La capacité de la salle doit être un entier strictement positif.")
        self._capacite = valeur

    @property
    def type(self) -> str:
        return self._type

    @type.setter
    def type(self, valeur: str):
        if not isinstance(valeur, str) or valeur.strip().lower() not in TYPES_SALLES:
            raise ValueError(f"Type de salle invalide '{valeur}'. Types autorisés : {TYPES_SALLES}")
        self._type = valeur.strip().lower()

    @property
    def equipements(self) -> list:
        return list(self._equipements)

    @equipements.setter
    def equipements(self, valeur):
        if not isinstance(valeur, list):
            raise ValueError("Les équipements doivent être fournis sous forme de liste.")
        self._equipements = [str(eq).strip() for eq in valeur if str(eq).strip()]

    # --- Méthodes métier (utiles pour le Générateur et la recherche de salles) ---
    def ajouter_equipement(self, equipement: str) -> None:
        eq = equipement.strip()
        if eq and not self.a_equipement(eq):
            self._equipements.append(eq)

    def a_equipement(self, equipement: str) -> bool:
        cible = equipement.strip().lower()
        return any(eq.lower() == cible for eq in self._equipements)

    def a_tous_equipements(self, equipements_requis: list) -> bool:
        return all(self.a_equipement(eq) for eq in equipements_requis)

    def peut_accueillir(self, effectif: int, equipements_requis=None, type_requis: str = None) -> bool:
        """Vérifie si la salle répond aux contraintes de capacité, équipements et type."""
        if self._capacite < effectif:
            return False
        if equipements_requis and not self.a_tous_equipements(equipements_requis):
            return False
        if type_requis and self._type != type_requis.strip().lower():
            return False
        return True

    # --- Conversion JSON stricte ---
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "nom": self._nom,
            "capacite": self._capacite,
            "type": self._type,
            "equipements": list(self._equipements),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Salle":
        if not isinstance(data, dict):
            raise ValueError("Les données doivent être un dictionnaire.")
        return cls(
            id=data["id"],
            nom=data["nom"],
            capacite=int(data["capacite"]),
            type=data["type"],
            equipements=data.get("equipements", []),
        )

    def __str__(self) -> str:
        return f"Salle {self._nom} [{self._type.upper()}] - Capacité : {self._capacite}"

    def __repr__(self) -> str:
        return f"Salle(id={self._id!r}, nom={self._nom!r}, capacite={self._capacite}, type={self._type!r})"

    def __eq__(self, other) -> bool:
        return isinstance(other, Salle) and self._id == other._id