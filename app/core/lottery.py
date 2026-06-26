import secrets
import uuid
from datetime import datetime
from typing import Optional, List, Tuple
from app.models.participant import Participant
from app.core.provably_fair import draw_provably_fair, generate_server_seed_commitment

ALGORITHM_NAME = "HMAC-SHA512 (Provably Fair Pure Function)"

class LotteryEngine:
    """
    Kura çekiliş mantığı.
    Provably Fair (Kanıtlanabilir Adalet) için HMAC-SHA512 kullanılarak deterministik çekiliş yapar.
    """

    def __init__(self, participants: List[Participant], server_seed: Optional[str] = None, client_seed: Optional[str] = None):
        if not isinstance(participants, list):
            raise TypeError("Katılımcı listesi 'list' tipinde olmalıdır.")
            
        self.participants = list(participants)
        self.draw_id = str(uuid.uuid4())
        
        # Server seed
        if server_seed:
            self.server_seed = server_seed
        else:
            self.server_seed = secrets.token_hex(32)
            
        # Client seed
        if client_seed:
            self.client_seed = client_seed
        else:
            self.client_seed = secrets.token_hex(8)
            
        # Taahhüt Hash (Çekiliş Öncesi Kullanıcıya Gösterilecek)
        self.server_seed_commitment = generate_server_seed_commitment(self.server_seed)

    def draw(
        self,
        num_winners: int,
        num_alternates: int
    ) -> Tuple[List[Participant], List[Participant]]:
        """
        Asil ve yedek kazananları seçer.

        Returns:
            (asil_listesi, yedek_listesi)

        Garanti:
            - Aynı kişi iki kez seçilemez.
            - Asil ve yedek listeleri çakışmaz.
            - num_winners + num_alternates > len(participants) ise ValueError fırlatır.
            - HMAC-SHA512 ile kesinlikle deterministiktir.
        """
        winners, alternates = draw_provably_fair(
            server_seed=self.server_seed,
            client_seed=self.client_seed,
            participants=self.participants,
            num_winners=num_winners,
            num_alternates=num_alternates
        )
        return winners, alternates
