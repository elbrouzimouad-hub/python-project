"""
Classe Module.
Correspond au fichier JSON : data/modules.json
"""


class Module:
    """Représente un module d'enseignement rattaché à une filière."""

    def __init__(self, id, code: str, nom: str, filiere_id, volume_horaire: float):
        self.id = id
        self.code = code
        self.nom = nom
        self.filiere_id = filiere_id
        self.volume_horaire = volume_horaire

    # --- Getters & Setters ---
    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant du module ne peut pas être vide.")
        self._id = valeur

    @property
    def code(self) -> str:
        return self._code

    @code.setter
    def code(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("Le code du module doit être une chaîne non vide.")
        self._code = valeur.strip().upper()

    @property
    def nom(self) -> str:
        return self._nom

    @nom.setter
    def nom(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("Le nom du module doit être une chaîne non vide.")
        self._nom = valeur.strip()

    @property
    def filiere_id(self):
        return self._filiere_id

    @filiere_id.setter
    def filiere_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la filière ne peut pas être vide.")
        self._filiere_id = valeur

    @property
    def volume_horaire(self) -> float:
        return self._volume_horaire

    @volume_horaire.setter
    def volume_horaire(self, valeur: float):
        if not isinstance(valeur, (int, float)) or isinstance(valeur, bool) or valeur <= 0:
            raise ValueError("Le volume horaire doit être un nombre strictement positif.")
        self._volume_horaire = valeur

    # --- Méthodes métier ---
    def nombre_seances_estime(self, duree_seance: float = 1.5) -> int:
        """Estime le nombre de séances nécessaires (par défaut 1h30 par séance)."""
        if duree_seance <= 0:
            raise ValueError("La durée d'une séance doit être strictement positive.")
        return int((self._volume_horaire + duree_seance - 1e-9) // duree_seance)

    # --- Conversion JSON stricte ---
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "code": self._code,
            "nom": self._nom,
            "filiere_id": self._filiere_id,
            "volume_horaire": self._volume_horaire,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Module":
        if not isinstance(data, dict):
            raise ValueError("Les données doivent être un dictionnaire.")
        return cls(
            id=data["id"],
            code=data["code"],
            nom=data["nom"],
            filiere_id=data["filiere_id"],
            volume_horaire=data["volume_horaire"],
        )

    def __str__(self) -> str:
        return f"{self._code} - {self._nom} ({self._volume_horaire}h)"

    def __repr__(self) -> str:
        return f"Module(id={self._id!r}, code={self._code!r}, volume_horaire={self._volume_horaire})"

    def __eq__(self, other) -> bool:
        return isinstance(other, Module) and self._id == other._id