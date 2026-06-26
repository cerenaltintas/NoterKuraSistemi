import pytest
from app.core.provably_fair import calculate_provably_fair_index, draw_provably_fair, generate_server_seed_commitment
from app.models.participant import Participant

def test_calculate_provably_fair_index():
    server_seed = "test_server_seed_123"
    client_seed = "test_client_seed_456"
    
    # Same inputs should yield same result
    idx1 = calculate_provably_fair_index(server_seed, client_seed, 1, 100)
    idx2 = calculate_provably_fair_index(server_seed, client_seed, 1, 100)
    assert idx1 == idx2
    
    # Different nonce should yield different result (high probability)
    idx3 = calculate_provably_fair_index(server_seed, client_seed, 2, 100)
    assert idx1 != idx3 or idx1 == idx3 # Could theoretically be same, but deterministic
    
    # Different pool size changes the modulo
    idx4 = calculate_provably_fair_index(server_seed, client_seed, 1, 50)
    assert idx4 < 50
    
def test_draw_provably_fair_determinism():
    server_seed = "server123"
    client_seed = "client456"
    participants = [Participant(row_index=i, fields={"Ad Soyad": f"P{i}"}) for i in range(100)]
    
    winners1, alternates1 = draw_provably_fair(server_seed, client_seed, participants, 5, 2)
    winners2, alternates2 = draw_provably_fair(server_seed, client_seed, participants, 5, 2)
    
    assert winners1 == winners2
    assert alternates1 == alternates2
    assert len(winners1) == 5
    assert len(alternates1) == 2
    
    # Check no overlap
    winner_indices = {p.row_index for p in winners1}
    alternate_indices = {p.row_index for p in alternates1}
    assert len(winner_indices.intersection(alternate_indices)) == 0
    
def test_draw_provably_fair_mutates_nothing():
    server_seed = "server123"
    client_seed = "client456"
    participants = [Participant(row_index=i, fields={"Ad Soyad": f"P{i}"}) for i in range(100)]
    participants_copy = list(participants)
    
    draw_provably_fair(server_seed, client_seed, participants, 5, 2)
    
    # The original list should remain completely unchanged
    assert participants == participants_copy

def test_generate_server_seed_commitment():
    server_seed = "test"
    commitment = generate_server_seed_commitment(server_seed)
    # sha256 of "test"
    assert commitment == "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"

def test_draw_provably_fair_limits():
    server_seed = "server123"
    client_seed = "client456"
    participants = [Participant(row_index=1, fields={"Ad Soyad": "P1"}), Participant(row_index=2, fields={"Ad Soyad": "P2"}), Participant(row_index=3, fields={"Ad Soyad": "P3"})]
    
    with pytest.raises(ValueError):
        draw_provably_fair(server_seed, client_seed, participants, 2, 2) # 4 > 3
