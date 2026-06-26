import secrets
from typing import Optional
from app.models.participant import Participant


class LotteryEngine:
    """
    Kura çekiliş mantığı.
    secrets.SystemRandom() kullanır — kriptografik olarak güvenli rastgelelik.
    """

    def __init__(self, participants: list[Participant]):
        self.participants = list(participants)
        self._rng = secrets.SystemRandom()

    def draw(
        self,
        num_winners: int,
        num_alternates: int
    ) -> tuple[list[Participant], list[Participant]]:
        """
        Asil ve yedek kazananları seçer.

        Returns:
            (asil_listesi, yedek_listesi)

        Garanti:
            - Aynı kişi iki kez seçilemez.
            - Asil ve yedek listeleri çakışmaz.
            - num_winners + num_alternates > len(participants) ise ValueError fırlatır.
        """
        total_needed = num_winners + num_alternates
        if total_needed > len(self.participants):
            raise ValueError(
                f"Toplam seçilecek kişi sayısı ({total_needed}) "
                f"katılımcı sayısını ({len(self.participants)}) aşıyor."
            )

        pool = list(self.participants)

        # Asil kazananları seç
        winners = self._rng.sample(pool, num_winners)

        # Asilleri havuzdan çıkar
        winners_set = set(id(p) for p in winners)
        remaining = [p for p in pool if id(p) not in winners_set]

        # Yedek kazananları geri kalanlardan seç
        alternates = self._rng.sample(remaining, num_alternates)

        return winners, alternates
