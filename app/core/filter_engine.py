"""
Filtreleme motoru: sayısal (>=, <=, >, <, ==, !=) ve metin (==, !=, içerir, ile başlar)
"""
from app.models.participant import Participant

OPERATORS = [">=", "<=", ">", "<", "==", "!=", "içerir", "ile başlar", "ile biter"]


class FilterRule:
    def __init__(self, field: str, operator: str, value: str):
        self.field    = field
        self.operator = operator
        self.value    = value.strip()

    def matches(self, participant: Participant) -> bool:
        raw = str(participant.fields.get(self.field, "")).strip()
        op  = self.operator
        val = self.value

        # Metin operatörleri
        if op == "içerir":
            return val.lower() in raw.lower()
        if op == "ile başlar":
            return raw.lower().startswith(val.lower())
        if op == "ile biter":
            return raw.lower().endswith(val.lower())

        # Önce sayısal karşılaştırma dene
        try:
            raw_n = float(raw.replace(",", "."))
            val_n = float(val.replace(",", "."))
            if op == ">=": return raw_n >= val_n
            if op == "<=": return raw_n <= val_n
            if op == ">":  return raw_n >  val_n
            if op == "<":  return raw_n <  val_n
            if op == "==": return raw_n == val_n
            if op == "!=": return raw_n != val_n
        except ValueError:
            pass

        # Metin eşitliği
        if op == "==": return raw.lower() == val.lower()
        if op == "!=": return raw.lower() != val.lower()

        return True

    def __repr__(self):
        return f"[{self.field}] {self.operator} '{self.value}'"


class FilterEngine:
    def __init__(self, rules: list[FilterRule] | None = None):
        self.rules: list[FilterRule] = rules or []

    def add_rule(self, field: str, operator: str, value: str):
        self.rules.append(FilterRule(field, operator, value))

    def remove_rule(self, index: int):
        if 0 <= index < len(self.rules):
            self.rules.pop(index)

    def clear(self):
        self.rules.clear()

    def apply(self, participants: list[Participant]) -> list[Participant]:
        """Tüm kuralları AND mantığıyla uygular."""
        if not self.rules:
            return participants
        return [p for p in participants if all(r.matches(p) for r in self.rules)]

    @staticmethod
    def find_duplicates(
        participants: list[Participant],
        key_field: str = "TC Kimlik No"
    ) -> dict[str, list[int]]:
        """
        Aynı key_field değerine sahip katılımcıları bulur.
        Returns: {değer: [satır_indeksleri]}
        """
        from collections import defaultdict
        seen: dict[str, list[int]] = defaultdict(list)
        for i, p in enumerate(participants):
            val = str(p.fields.get(key_field, "")).strip()
            if val:
                seen[val].append(i)
        return {k: v for k, v in seen.items() if len(v) > 1}
