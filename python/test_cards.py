import random
from collections import Counter
from itertools import combinations

from cards import DECK, HAND_NAMES, score


def s(text):
    return score(text.split())


assert len(set(DECK)) == 52

# One example of each tricky case.
assert s("As Ks 7d 7c Kh 2s 3d") == (2, 13, 7, 14)      # two pair, ace kicker
assert s("Ah 2c 3d 4s 5h Kd Kc") == (4, 5)              # ace counts as 1
assert s("Qh Kc Ad 2s 3h 7d 8c")[0] == 0                # no wrap-around straight
assert s("As Ac Kd Kh Qs Qc Jd") == (2, 14, 13, 12)     # three pairs: use the best two
assert s("As Ac Ad Kh Kc Ks 2d") == (6, 14, 13)         # two threes: full house
assert s("7s 7c 7d 7h Kc Ks Ad") == (7, 7, 14)          # kicker is the ace, not the pair
assert s("2h 5h 7h 9h Kh Ks Kd")[0] == 5                # flush beats three of a kind
assert s("5h 6h 7h 8h Kh 9c 2d")[0] == 5                # flush + straight, not a straight flush
# Kickers and ties.
assert s("As Kd 7c 5h 2s") > s("Ac Qd 7h 5s 2c")
assert s("As Ks Qd Jc Th 2c 3d") == s("Ad Kc Qd Jc Th 9c 9d")  # same straight: tie

# 7-card scores match trying all 21 ways to pick 5 cards.
rng = random.Random(1)
for _ in range(20_000):
    cards = rng.sample(DECK, 7)
    assert score(cards) == max(score(five) for five in combinations(cards, 5)), cards

# Every 5-card hand: the counts must match the known ones.
counts = Counter(score(five)[0] for five in combinations(DECK, 5))
known = [1_302_540, 1_098_240, 123_552, 54_912, 10_200, 5_108, 3_744, 624, 40]
for kind, name in enumerate(HAND_NAMES):
    print(f"{name:16} {counts[kind]:>9,}")
    assert counts[kind] == known[kind], name

print("All card tests pass.")
