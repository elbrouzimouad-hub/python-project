"""
Classe Seance (Affectation pédagogique).
Correspond au fichier JSON : data/affectations.json
"""

from models.constants import TYPES_SEANCES


class Seance:
    """Représente une séance pédagogique reliant un module, un enseignant et un groupe."""

    def __init__(self, id, module_id, prof_id, groupe_id, type: str, duree: float):
        self.id = id
        self.module_id = module_id
        self.prof_id = prof_id
        self.groupe_id = groupe_id
        self.type = type
        self.duree = duree

    # --- Getters & Setters ---
    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la séance ne peut pas être vide.")
        self._id = valeur

    @property
    def module_id(self):
        return self._module_id

    @module_id.setter
    def module_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant du module ne peut pas être vide.")
        self._module_id = valeur

    @property
    def prof_id(self):
        return self._prof_id

    @prof_id.setter
    def prof_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de l'enseignant ne peut pas être vide.")
        self._prof_id = valeur

    @property
    def groupe_id(self):
        return self._groupe_id

    @groupe_id.setter
    def groupe_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant du groupe ne peut pas être vide.")
        self._groupe_id = valeur

    @property
    def type(self) -> str:
        return self._type

    @type.setter
    def type(self, valeur: str):
        formes = {t.lower(): t for t in TYPES_SEANCES}
        if not isinstance(valeur, str) or valeur.strip().lower() not in formes:
            raise ValueError(f"Type de séance invalide '{valeur}'. Types autorisés : {TYPES_SEANCES}")
        self._type = formes[valeur.strip().lower()]

    @property
    def duree(self) -> float:
        return self._duree

    @duree.setter
    def duree(self, valeur: float):
        if not isinstance(valeur, (int, float)) or isinstance(valeur, bool) or valeur != 90:
            raise ValueError("La durée de la séance doit être de 90 minutes.")
        self._duree = valeur

    # --- Méthodes métier ---
    def type_salle_recommande(self) -> str:
        """Retourne le type de salle adapté selon la nature de la séance."""
        if self._type == "TP":
            return "tp"
        if self._type in ("Cours", "CM", "Examen"):
            return "amphi"
        return "cours"

    # --- Conversion JSON stricte ---
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "module_id": self._module_id,
            "prof_id": self._prof_id,
            "groupe_id": self._groupe_id,
            "type": self._type,
            "duree": self._duree,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Seance":
        if not isinstance(data, dict):
            raise ValueError("Les données doivent être un dictionnaire.")
        return cls(
            id=data["id"],
            module_id=data["module_id"],
            prof_id=data["prof_id"],
            groupe_id=data["groupe_id"],
            type=data["type"],
            duree=data["duree"],
        )

    def __str__(self) -> str:
        return (
            f"Séance #{self._id} ({self._type.upper()}, {self._duree} min) "
            f"- Module:{self._module_id}, Prof:{self._prof_id}, Groupe:{self._groupe_id}"
        )

    def __repr__(self) -> str:
        return f"Seance(id={self._id!r}, type={self._type!r}, duree={self._duree})"

    def __eq__(self, other) -> bool:
        return isinstance(other, Seance) and self._id == other._id