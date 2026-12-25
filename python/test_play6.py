import re
from random import Random

from match6 import BOTS
from play6 import play_hand
from tree6 import build_tree

root = build_tree()
CARD = r"\b[2-9TJQKA][cdhs]\b"


def play(bot, me, rng, ask):
    lines = []
    return play_hand(bot, root, me, rng, ask, lines.append), lines


# 3,000 hands where everyone picks at random. play_hand itself checks that the betting
# tree and the real hand agree on whose turn it is.
rng = Random(1)
seen = {"folded out": 0, "no betting": 0, "2-player flop": 0}
for number in range(3000):
    profit, lines = play(BOTS["random"], number % 6, rng, lambda options: rng.choice(list(options)))
    text = "\n".join(lines)
    assert -5000 <= profit <= 25_000
    sign = "+" if profit >= 0 else "-"
    assert lines[-1] == f"Your result: {sign}${abs(profit) / 100:.2f}"
    folds = sum(line.startswith("  ") and " fold" in line for line in lines)
    shown = [line for line in lines if re.match(rf"  (You|Bot \d \(.*\)): {CARD}", line)]
    # Cards are only shown at a showdown, and only by players who did not fold.
    assert len(shown) == (0 if folds == 5 else 6 - folds)
    assert sum("Bot" in line and bool(re.search(CARD, line)) for line in lines) == sum(
        "Bot" in line for line in shown)
    if shown:
        # What the winners get adds up to the pot.
        pot = float(re.search(r"^Board: .*pot \$([\d.]+)", text, re.M)[1])
        gets = sum(float(x) for x in re.findall(r"gets \$([\d.]+)", text))
        assert abs(pot - gets) < 0.001
    seen["folded out"] += folds == 5
    seen["no betting"] += "no more betting" in text
    seen["2-player flop"] += "Flop:" in text
    assert not ("no more betting" in text and "Flop:" in text)
assert min(seen.values()) > 20, seen

# Always folding costs the blind, and nothing in the other seats.
for me, cost in enumerate([0, -50, -100, 0, 0, 0]):
    fold = lambda options: "f" if "f" in options else "c"  # noqa: E731
    assert play(BOTS["always all-in"], me, rng, fold)[0] == cost

# The first raise is to $3.50, or $4.50 after one call.
menus = []
stop = lambda options: menus.append(options) or "f"  # noqa: E731
play(BOTS["always call"], 3, rng, stop)
play(BOTS["always call"], 4, rng, stop)
assert [menu["p"] for menu in menus] == ["raise to $3.50", "raise to $4.50"]

print("All 6-player play tests pass.", seen)
