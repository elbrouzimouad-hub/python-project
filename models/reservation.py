"""
Classe Reservation.
Correspond au fichier JSON : data/reservations.json
"""

from models.constants import creneau_valide, STATUTS_RESERVATION


class Reservation:
    """Représente une demande de réservation ponctuelle d'une salle par un enseignant."""

    def __init__(
        self,
        id,
        prof_id,
        salle_id,
        date: str,
        creneau: str,
        statut: str = "en_attente",
    ):
        self.id = id
        self.prof_id = prof_id
        self.salle_id = salle_id
        self.date = date
        self.creneau = creneau
        self.statut = statut

    # --- Getters & Setters ---
    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la réservation ne peut pas être vide.")
        self._id = valeur

    @property
    def prof_id(self):
        return self._prof_id

    @prof_id.setter
    def prof_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de l'enseignant ne peut pas être vide.")
        self._prof_id = valeur

    @property
    def salle_id(self):
        return self._salle_id

    @salle_id.setter
    def salle_id(self, valeur):
        if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            raise ValueError("L'identifiant de la salle ne peut pas être vide.")
        self._salle_id = valeur

    @property
    def date(self) -> str:
        return self._date

    @date.setter
    def date(self, valeur: str):
        if not isinstance(valeur, str) or not valeur.strip():
            raise ValueError("La date de réservation doit être une chaîne non vide (ex: '2026-12-10').")
        self._date = valeur.strip()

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

    @property
    def statut(self) -> str:
        return self._statut

    @statut.setter
    def statut(self, valeur: str):
        if isinstance(valeur, str) and valeur.strip().lower() == "rejetee":
            valeur = "refusee"
        if not isinstance(valeur, str) or valeur.strip().lower() not in STATUTS_RESERVATION:
            raise ValueError(
                f"Statut invalide '{valeur}'. Statuts autorisés : {STATUTS_RESERVATION}"
            )
        self._statut = valeur.strip().lower()

    # --- Méthodes métier ---
    def valider(self) -> None:
        """Valide la demande de réservation (action Administrateur)."""
        self._statut = "validee"

    def rejeter(self) -> None:
        """Rejette la demande de réservation (action Administrateur)."""
        self._statut = "refusee"

    def est_en_attente(self) -> bool:
        return self._statut == "en_attente"

    def est_validee(self) -> bool:
        return self._statut == "validee"

    # --- Conversion JSON stricte ---
    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "prof_id": self._prof_id,
            "salle_id": self._salle_id,
            "date": self._date,
            "creneau": self._creneau,
            "statut": self._statut,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Reservation":
        if not isinstance(data, dict):
            raise ValueError("Les données doivent être un dictionnaire.")
        return cls(
            id=data["id"],
            prof_id=data["prof_id"],
            salle_id=data["salle_id"],
            date=data["date"],
            creneau=data["creneau"],
            statut=data.get("statut", "en_attente"),
        )

    def __str__(self) -> str:
        return (
            f"Réservation #{self._id} | Prof:{self._prof_id} | Salle:{self._salle_id} | "
            f"{self._date} ({self._creneau}) -> [{self._statut.upper()}]"
        )

    def __repr__(self) -> str:
        return f"Reservation(id={self._id!r}, date={self._date!r}, statut={self._statut!r})"

    def __eq__(self, other) -> bool:
        return isinstance(other, Reservation) and self._id == other._id