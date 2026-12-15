from dataclasses import dataclass


@dataclass
class Magazzino:
    id: int
    nome: str
    citta: str
    superficie: int
    capienza: int
    attivo: int

    def __str__(self):
        return f"[{self.id}] {self.nome} ({self.citta})"

    def __repr__(self):
        return f"[{self.id}] {self.nome} ({self.citta})"

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if isinstance(other, Magazzino):
            return self.id == other.id
        return False