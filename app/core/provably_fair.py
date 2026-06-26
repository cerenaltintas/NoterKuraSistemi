from __future__ import annotations

import hmac
import hashlib
from typing import List, Sequence, Tuple

from app.models.participant import Participant

def calculate_provably_fair_index(
    server_seed: str,
    client_seed: str,
    nonce: int,
    pool_size: int,
) -> int:
    """
    Saf Fonksiyon (Pure Function): Verilen tohumlar ve nonce değeri ile
    0 ile (pool_size - 1) arasında deterministik bir indeks üretir.

    Hash = HMAC-SHA512(Server_Seed, Client_Seed + ":" + Str(Nonce))
    İndeks = HexToInt(Hash) % pool_size

    Bu fonksiyon; HTML doğrulama aracındaki (dogrulama_araci.html)
    hmacSha512 + getModFromHex mantığıyla matematiksel olarak birebir aynıdır.
    """
    if pool_size <= 0:
        raise ValueError("pool_size sıfırdan büyük olmalıdır.")

    message: bytes = f"{client_seed}:{nonce}".encode("utf-8")
    key: bytes = server_seed.encode("utf-8")

    # HMAC-SHA512 hesaplaması (JS: crypto.subtle.sign("HMAC", ...) ile aynı)
    hmac_obj = hmac.new(key, message, hashlib.sha512)
    hash_hex: str = hmac_obj.hexdigest()

    # Hexadecimal string → BigInt % pool_size (JS: BigInt('0x' + hex) % BigInt(mod))
    hash_int: int = int(hash_hex, 16)
    return hash_int % pool_size


def draw_provably_fair(
    server_seed: str,
    client_seed: str,
    participants: Sequence[Participant],
    num_winners: int,
    num_alternates: int,
) -> Tuple[List[Participant], List[Participant]]:
    """
    Saf Fonksiyon: Orijinal listeyi değiştirmeden kazananları ve yedekleri seçer.
    Deterministik çalışır — aynı girdiler her zaman aynı çıktıyı üretir.

    Algoritma (HTML aracıyla birebir aynı):
      pool = list(participants)   # orijinal sıra korunur
      nonce = 1
      for i in range(num_winners):
          idx = calculate_provably_fair_index(server_seed, client_seed, nonce, len(pool))
          winner = pool.pop(idx)  # havuzdan çıkar → çakışma engellenir
          nonce += 1
      for i in range(num_alternates):
          idx = calculate_provably_fair_index(server_seed, client_seed, nonce, len(pool))
          alternate = pool.pop(idx)
          nonce += 1

    Args:
        server_seed:    Çekiliş öncesi taahhüt edilen sunucu tohumu.
        client_seed:    Kullanıcı tarafından sağlanan çekiliş güvenlik kodu.
        participants:   Orijinal girdi sırasına göre katılımcı listesi.
        num_winners:    Seçilecek asil kazanan sayısı.
        num_alternates: Seçilecek yedek kazanan sayısı.

    Returns:
        (winners, alternates): Her biri orijinal Participant nesnelerinden oluşan liste.

    Raises:
        ValueError: Toplam seçim sayısı katılımcı sayısını aşarsa.
    """
    total_needed: int = num_winners + num_alternates
    if total_needed > len(participants):
        raise ValueError(
            f"Seçilecek kişi sayısı ({total_needed}), "
            f"katılımcı sayısından ({len(participants)}) büyük olamaz."
        )

    pool: List[Participant] = list(participants)  # Saf kopya (Pure function kuralı)
    winners: List[Participant] = []
    alternates: List[Participant] = []
    nonce: int = 1

    # Asil kazananları seç
    for _ in range(num_winners):
        idx = calculate_provably_fair_index(server_seed, client_seed, nonce, len(pool))
        winners.append(pool.pop(idx))
        nonce += 1

    # Yedek kazananları seç
    for _ in range(num_alternates):
        idx = calculate_provably_fair_index(server_seed, client_seed, nonce, len(pool))
        alternates.append(pool.pop(idx))
        nonce += 1

    return winners, alternates

def generate_server_seed_commitment(server_seed: str) -> str:
    """
    Server seed için çekiliş öncesi taahhüt (commitment) hash'ini oluşturur.
    SHA-256(Server_Seed)
    """
    return hashlib.sha256(server_seed.encode('utf-8')).hexdigest()
