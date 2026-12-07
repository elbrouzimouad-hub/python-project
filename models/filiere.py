"""
Classe Filiere.
Correspond au fichier JSON : data/filieres.json
"""


class Filiere:
    """Représente une filière universitaire (ex: Licence Ingénierie des Données)."""

    def __init__(self, id, code: str, nom: str, niveau: str):
        self.id = id
        self.code = code
        self.nom = nom
        self.niveau = niveau
        # Relations d'agrégation en mémoire (non persistées dans filieres.json)
        self._groupes = []
        self._modules = []

    # --- Getters & Setters ---
    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la filière ne peut pas être vide.")
        self._id = valeur

    @property
    def code(self) -> str:
        return self._code

    @code.setter
    def code(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("Le code de la filière doit être une chaîne non vide.")
        self._code = valeur.strip().upper()

    @property
    def nom(self) -> str:
        return self._nom

    @nom.setter
    def nom(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("Le nom de la filière doit être une chaîne non vide.")
        self._nom = valeur.strip()

    @property
    def niveau(self) -> str:
        return self._niveau

    @niveau.setter
    def niveau(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("Le niveau de la filière doit être une chaîne non vide.")
        self._niveau = valeur.strip()

    # --- Relations (Agrégation) ---
    @property
    def groupes(self) -> list:
        return list(self._groupes)

    @property
    def modules(self) -> list:
        return list(self._modules)

    def ajouter_groupe(self, groupe) -> None:
        if groupe.filiere_id != self._id:
            raise ValueError("Ce groupe n'appartient pas à cette filière.")
        if groupe not in self._groupes:
            self._groupes.append(groupe)

    def ajouter_module(self, module) -> None:
        if module.filiere_id != self._id:
            raise ValueError("Ce module n'appartient pas à cette filière.")
        if module not in self._modules:
            self._modules.append(module)

    def effectif_total(self) -> int:
        """Calcule l'effectif cumulé des groupes rattachés à la filière."""
        return sum(g.effectif for g in self._groupes)

    # --- Conversion JSON stricte ---
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "code": self._code,
            "nom": self._nom,
            "niveau": self._niveau,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Filiere":
        if not isinstance(data, dict):
            raise ValueError("Les données doivent être un dictionnaire.")
        return cls(
            id=data["id"],
            code=data["code"],
            nom=data["nom"],
            niveau=data["niveau"],
        )

    def __str__(self) -> str:
        return f"{self._code} - {self._nom} ({self._niveau})"

    def __repr__(self) -> str:
        return f"Filiere(id={self._id!r}, code={self._code!r}, niveau={self._niveau!r})"

    def __eq__(self, other) -> bool:
        return isinstance(other, Filiere) and self._id == other._id