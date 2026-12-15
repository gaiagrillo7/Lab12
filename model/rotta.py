from dataclasses import dataclass
from datetime import timedelta


@dataclass
class Rotta:
    id: int
    id_magazzino1: int
    id_magazzino2: int
    distanza: float
    tipo_strada: str
    durata: timedelta
    anno: int

    def __str__(self):
        return f"Rotta {self.id}: {self.id_magazzino1} <-> {self.id_magazzino2} ({self.distanza} km, {self.tipo_strada})"

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if isinstance(other, Rotta):
            return self.id == other.id
        return False