import random
from itertools import combinations

from cards import DECK, score
from equity import equity

rng = random.Random(1)


def close(answer, expected, room=0.015):
    print(f"got {answer:.3f}, expected {expected:.3f}")
    assert abs(answer - expected) < room


# Known chances before the flop.
close(equity(["As", "Ah"], known=[["Kd", "Kc"]], deals=20_000, rng=rng), 0.82)
close(equity(["As", "Ah"], deals=20_000, rng=rng), 0.852)
close(equity(["As", "Ah"], opponents=5, deals=20_000, rng=rng), 0.492)
close(equity(["7s", "2h"], deals=20_000, rng=rng), 0.346)

# All 5 board cards out: compare with every possible opponent hand.
mine, board = ["As", "Kd"], ["Ah", "7c", "7d", "9s", "2h"]
deck = [card for card in DECK if card not in mine + board]
my_score = score(mine + board)
results = [score([*hand, *board]) for hand in combinations(deck, 2)]
exact = sum(1 if my_score > other else 0.5 if my_score == other else 0
            for other in results) / len(results)
close(equity(mine, board=board, deals=20_000, rng=rng), exact)

# Certain results.
royal = ["As", "Ks", "Qs", "Js", "Ts"]
assert equity(["2c", "3d"], opponents=3, board=royal, deals=200, rng=rng) == 0.25  # all tie
assert equity(["As", "Ks"], opponents=5, board=["Qs", "Js", "Ts"], deals=200, rng=rng) == 1

print("All chance-of-winning tests pass.")
