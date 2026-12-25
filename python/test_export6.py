# Tests for the strategy file of the advisor page.
from export6 import PREFLOP_GROUPS, all_spots, pack, unpack
from groups import group
from cards import DECK
from tree6 import build_tree

# Every starting hand has exactly one place.
hands = {group([a, b]) for a in DECK for b in DECK if a != b}
assert len(PREFLOP_GROUPS) == 169 and set(PREFLOP_GROUPS) == hands

# 6,068 preflop situations x 169 hands, and no spot appears twice.
order = list(all_spots(build_tree()))
names = [name for name, _ in order]
assert len(set(names)) == len(names)
assert sum(name.split(" ")[1] in hands for name in names) == 6068 * 169

# Packing and unpacking keeps chances and practice, also for spots that were never seen.
first, second, third = names[:3]
moves = order[0][1]
policy = {first: [1.0] + [0.0] * (moves - 1), second: [1 / moves] * moves}
spots = unpack(order, pack(order, policy, {first: 100, second: 99}))
assert spots[first] == (2, policy[first])
assert spots[second][0] == 1
assert all(abs(p - 1 / moves) < 0.002 for p in spots[second][1])
assert spots[third] == (0, [0] * moves)

print("all export tests pass")
