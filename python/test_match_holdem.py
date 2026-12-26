from match_holdem import BOTS, match, rule_move
from train_holdem import TREE
from tree import walk

nodes = {node.name: node for node in walk(TREE)}


def rule(name, group):
    return rule_move(nodes[name], group)


# Preflop
assert rule("", "22") == rule("", "A2o") == rule("", "JTs") == "h"
assert rule("", "T9s") == rule("h", "72o") == "c"
assert rule("a", "99") == rule("a", "AQo") == rule("a", "AKs") == "c"
assert rule("a", "88") == rule("a", "AJs") == rule("a", "KQs") == "f"
assert rule("h", "AA") == "c"              # no half pot raise left, so just call
# After the flop
assert rule("hc/", "7") == "h" and rule("hc/q", "9") == "c"
assert rule("hc/", "5") == rule("hc/", "3d") == rule("hc/", "2") == "c"
assert rule("hc/h", "5") == rule("hc/h", "3d") == "c" and rule("hc/h", "4") == "f"
assert rule("hc/a", "8") == "c" and rule("hc/a", "7") == rule("hc/a", "7d") == "f"

# One deal by hand: AA against 72o, all-in bot against rule bot, both seats.
# All-in bot with AA: 72o folds, +$1. With 72o it runs into AA and loses $50.
deal = [["AA", "9", "9", "9"], ["72o", "0", "0", "0"], 0]
average, _ = match(BOTS["always all-in"], BOTS["rule bot"], [deal, deal])
assert average == (100 - 5000) / 2

# A bot is worth exactly 0 against itself, because both seats see the same cards.
for bot in BOTS.values():
    assert abs(match(bot, bot, [deal, deal])[0]) < 1e-6

print("All hold'em match tests pass.")
