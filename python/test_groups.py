from itertools import combinations
from random import Random

from cards import DECK
from groups import group, make_deal, strong_draw

# Preflop: 169 different starting hands.
assert group(["As", "Kd"]) == group(["Kh", "Ac"]) == "AKo"
assert group(["2s", "Ts"]) == "T2s" and group(["7c", "7h"]) == "77"
assert len({group(list(hand)) for hand in combinations(DECK, 2)}) == 169


def draw(mine, board):
    return strong_draw(mine.split(), board.split())


assert draw("Ah Kh", "2h 7h 9c")          # flush draw: 9 hearts left
assert draw("Ah Kd", "2h 7h 9h")          # also 9 hearts, using only the ace
assert draw("8s 9d", "7c Th 2d")          # any 6 or J makes a straight: 8 cards
assert not draw("9s 8d", "5c 6h Kd")      # only a 7 helps: 4 cards
assert not draw("Ah Kh", "2h 7h 9h")      # already a flush
assert not draw("As Kd", "2h 7h 9h Jh")   # a heart gives everyone the same flush
assert not draw("As Ad", "5c 6h 7d 8s")   # a 4 or 9 gives everyone the same straight
assert not draw("7s 7d", "7h 2c Kd")      # full house cards do not count as a draw

# After the flop: chance of winning in steps of 10%, plus "d" for a strong draw.
rng = Random(1)
assert group("As Ah".split(), "Ad 7c 2h".split(), rng) == "9"
assert group("3c 2d".split(), "As Ks Qh 9d 7c".split(), rng) == "0"
assert group("As Ks".split(), "Qs Js Ts 2d 3h".split(), rng) == "9"    # wins 100%
assert group("Ah Kh".split(), "2h 7h 9c".split(), rng)[1:] == "d"

# A prepared deal: 4 groups per player, and who wins (0 = player 0, 1 = tie, 2 = player 1).
for _ in range(50):
    first, second, result = make_deal(rng)
    assert len(first) == len(second) == 4 and result in (0, 1, 2)
    assert "d" not in first[3] + second[3]  # no cards to come on the river
assert make_deal(Random(5)) == make_deal(Random(5))  # same seed, same deal

print("All group tests pass.")
