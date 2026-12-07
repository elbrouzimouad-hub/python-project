"""
Classe EmploiDuTemps (Créneau planifié dans l'emploi du temps).
Correspond au fichier JSON : data/emplois_du_temps.json
"""

from models.constants import JOURS_VALIDES, creneau_valide


class EmploiDuTemps:
    """Représente une affectation planifiée (séance + groupe + salle + jour + créneau)."""

    def __init__(self, id, groupe_id, seance_id, salle_id, jour: str, creneau: str):
        self.id = id
        self.groupe_id = groupe_id
        self.seance_id = seance_id
        self.salle_id = salle_id
        self.jour = jour
        self.creneau = creneau

    # --- Getters & Setters ---
    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de l'emploi du temps ne peut pas être vide.")
        self._id = valeur

    @property
    def groupe_id(self):
        return self._groupe_id

    @groupe_id.setter
    def groupe_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant du groupe ne peut pas être vide.")
        self._groupe_id = valeur

    @property
    def seance_id(self):
        return self._seance_id

    @seance_id.setter
    def seance_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la séance ne peut pas être vide.")
        self._seance_id = valeur

    @property
    def salle_id(self):
        return self._salle_id

    @salle_id.setter
    def salle_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la salle ne peut pas être vide.")
        self._salle_id = valeur

    @property
    def jour(self) -> str:
        return self._jour

    @jour.setter
    def jour(self, valeur: str):
        if not isinstance(valeur, str):
            raise ValueError("Le jour doit être une chaîne de caractères.")
        jour_normalise = valeur.strip().capitalize()
        if jour_normalise not in JOURS_VALIDES:
            raise ValueError(f"Jour invalide '{valeur}'. Jours autorisés : {JOURS_VALIDES}")
        self._jour = jour_normalise

    @property
    def creneau(self) -> str:
        return self._creneau

    @creneau.setter
    def creneau(self, valeur: str):
        if not isinstance(valeur, str) or not creneau_valide(valeur.strip()):
            raise ValueError(
                f"Créneau invalide '{valeur}'. Format attendu : HH:MM-HH:MM"
            )
        self._creneau = valeur.strip()

    # --- Méthodes métier ---
    def meme_moment(self, autre: "EmploiDuTemps") -> bool:
        """Retourne True si deux entrées occupent le même jour et le même créneau."""
        return self._jour == autre.jour and self._creneau == autre.creneau

    def est_en_conflit_avec(self, autre: "EmploiDuTemps") -> bool:
        """Détecte un conflit direct de salle ou de groupe au même créneau."""
        if not self.meme_moment(autre):
            return False
        return self._salle_id == autre.salle_id or self._groupe_id == autre.groupe_id

    # --- Conversion JSON stricte ---
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "groupe_id": self._groupe_id,
            "seance_id": self._seance_id,
            "salle_id": self._salle_id,
            "jour": self._jour,
            "creneau": self._creneau,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "EmploiDuTemps":
        if not isinstance(data, dict):
            raise ValueError("Les données doivent être un dictionnaire.")
        return cls(
            id=data["id"],
            groupe_id=data["groupe_id"],
            seance_id=data["seance_id"],
            salle_id=data["salle_id"],
            jour=data["jour"],
            creneau=data["creneau"],
        )

    def __str__(self) -> str:
        return (
            f"{self._jour} {self._creneau} | Salle:{self._salle_id} | "
            f"Groupe:{self._groupe_id} | Séance:{self._seance_id}"
        )

    def __repr__(self) -> str:
        return f"EmploiDuTemps(id={self._id!r}, jour={self._jour!r}, creneau={self._creneau!r})"

    def __eq__(self, other) -> bool:
        return isinstance(other, EmploiDuTemps) and self._id == other._id