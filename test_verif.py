import uuid
import json
from app.models.participant import Participant
from app.core.lottery import LotteryEngine
from app.core.provably_fair import draw_provably_fair

# Mock participants
participants = []
for i in range(1, 51):
    p = Participant(row_index=i, fields={"ID": str(i), "Ad": f"İsim{i}"})
    participants.append(p)

server_seed = "68e28c0ff9baf8211a6da34a575cb2526e5aea10488f71a9a3b709b43bda8b"
client_seed = "f8415eb05d98d90987dd1359261ecb32"

engine = LotteryEngine(participants, server_seed=server_seed, client_seed=client_seed)
winners, alternates = engine.draw(5, 5)

print("Engine first winner:", winners[0].id)

# Now simulate DB save and restore
non_winners = [p for p in participants if p not in winners and p not in alternates]
all_parts = winners + alternates + non_winners
all_parts.sort(key=lambda p: p.row_index)

calc_winners, _ = draw_provably_fair(server_seed, client_seed, all_parts, 1, 0)
print("Verif first winner:", calc_winners[0].id)

if winners[0].id == calc_winners[0].id:
    print("MATCHES!")
else:
    print("MISMATCH!")
