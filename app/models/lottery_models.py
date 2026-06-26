from dataclasses import dataclass, field
from typing import List, Optional
import secrets

@dataclass
class ServerSeed:
    value: str

    @classmethod
    def generate_new(cls) -> "ServerSeed":
        """Generates a secure 32-byte hex string (64 characters)."""
        return cls(value=secrets.token_hex(32))

@dataclass
class Nonce:
    value: int

    def increment(self):
        self.value += 1

@dataclass
class ProvablyFairConfig:
    server_seed: ServerSeed

@dataclass
class DrawResult:
    winners: List[str]  # Participant IDs or Hashes
    alternates: List[str]
    provably_fair_config: ProvablyFairConfig
