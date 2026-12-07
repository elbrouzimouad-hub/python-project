"""
Classe Groupe.
Correspond au fichier JSON : data/groupes.json
"""


class Groupe:
    """Représente un groupe d'étudiants associé à une filière."""

    def __init__(self, id, nom: str, filiere_id, effectif: int):
        self.id = id
        self.nom = nom
        self.filiere_id = filiere_id
        self.effectif = effectif

    # --- Getters & Setters ---
    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant du groupe ne peut pas être vide.")
        self._id = valeur

    @property
    def nom(self) -> str:
        return self._nom

    @nom.setter
    def nom(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("Le nom du groupe doit être une chaîne non vide.")
        self._nom = valeur.strip()

    @property
    def filiere_id(self):
        return self._filiere_id

    @filiere_id.setter
    def filiere_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la filière associée ne peut pas être vide.")
        self._filiere_id = valeur

    @property
    def effectif(self) -> int:
        return self._effectif

    @effectif.setter
    def effectif(self, valeur: int):
        if not isinstance(valeur, int) or isinstance(valeur, bool) or valeur <= 0:
            raise ValueError("L'effectif du groupe doit être un entier strictement positif.")
        self._effectif = valeur

    # --- Méthodes métier ---
    def est_compatible_avec_salle(self, salle) -> bool:
        """Vérifie la contrainte stricte : capacité salle >= effectif du groupe."""
        return salle.capacite >= self._effectif

    # --- Conversion JSON stricte ---
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "nom": self._nom,
            "filiere_id": self._filiere_id,
            "effectif": self._effectif,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Groupe":
        if not isinstance(data, dict):
            raise ValueError("Les données doivent être un dictionnaire.")
        return cls(
            id=data["id"],
            nom=data["nom"],
            filiere_id=data["filiere_id"],
            effectif=int(data["effectif"]),
        )

    def __str__(self) -> str:
        return f"Groupe {self._nom} ({self._effectif} étudiants)"

    def __repr__(self) -> str:
        return f"Groupe(id={self._id!r}, nom={self._nom!r}, effectif={self._effectif})"

    def __eq__(self, other) -> bool:
        return isinstance(other, Groupe) and self._id == other._id