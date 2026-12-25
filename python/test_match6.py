import json

from deals6 import DEALS6_FILE
from match6 import BOTS, bot_profit, match, rule_move
from tree6 import FLOPS, build_tree, walk

root = build_tree()
nodes = {node.name: node for node in walk(root)}


def rule(line, hands):
    return "".join(rule_move(nodes[line], hand) for hand in hands.split())


# Preflop, straight from the table in the spec.
assert rule("", "88 AA ATo AKs KQo KQs") == "pppppp"
assert rule("", "77 22 KJo JTo A2s 65s T9s") == "ccccccc"
assert rule("", "A9o K9s 54s 75s T9o 72o") == "ffffff"
assert rule("p", "QQ AA AKo AKs") == "aaaa"
assert rule("p", "77 JJ AQo AJs KQs") == "ccccc"
assert rule("p", "66 AJo KQo ATs 65s") == "fffff"
assert rule("pa", "QQ AKo JJ AQs") == rule("a", "QQ AKo JJ AQs") == "ccff"
assert rule("ccccc", "72o") == "c"  # the big blind checks for free

# After the flop, same rules as step 2.
flop = FLOPS[750, 4650]  # the $7.50 pot
after = {node.name.split(":")[1]: node for node in walk(flop)}
assert [rule_move(after[""], g) for g in ("7", "6", "0")] == ["h", "c", "c"]
assert [rule_move(after["q"], g) for g in ("9", "5", "3d", "4")] == ["c", "c", "c", "f"]
assert [rule_move(after["a"], g) for g in ("8", "7", "9")] == ["c", "f", "c"]

deals = json.loads(DEALS6_FILE.read_text())[:3000]


def only(letter):
    return lambda node, group: [float(move == letter) for move in node.moves]


# Always folding costs only the blinds: ($0.50 + $1) / 6 = 25 cents a hand.
folder = lambda node, group: only("f" if "f" in node.moves else "c")(node, group)  # noqa: E731
average, margin = match(folder, BOTS["always all-in"], root, deals)
assert average == -25 and margin == 0
# Six equal bots: what one seat wins the others lose, so every deal adds up to 0.
for name in ("always call", "always all-in", "rule bot"):
    for deal in deals:
        assert abs(sum(bot_profit(BOTS[name], BOTS[name], root, deal, me)
                       for me in range(6))) < 1e-6, name

# One deal worked out by hand: everyone all-in, seat 2 has the best hand: +$250.
deal = [["AA", "5", "5", "5"]] * 6 + [[0, 1, 5, 2, 3, 4]]
all_in = BOTS["always all-in"]
assert bot_profit(all_in, all_in, root, deal, 2) == 25_000
assert bot_profit(all_in, all_in, root, deal, 0) == -5_000
# Half fold, half call as seat 2 (the big blind): half of -$1 and half of +$250.
half = lambda node, group: [0.5, 0.5]  # noqa: E731
assert bot_profit(half, all_in, root, deal, 2) == 0.5 * -100 + 0.5 * 25_000

print("All 6-player match tests pass.")
