# Write test values for the advisor page, so its TypeScript code can be checked against Python.
import hashlib
import json
from pathlib import Path
from random import Random

from cards import DECK, score
from equity import equity
from export6 import ENOUGH, all_spots
from groups import strong_draw
from holdem import Hand
from train6 import STATE6_FILE, load_state, make_policy
from tree6 import FLOPS, build_tree, walk

OUT = Path(__file__).parent.parent / "web" / "test" / "holdem-reference.json"


def random_hand(rng):
    """One hand with uneven stacks and random moves, with everything the rules said."""
    n = rng.randint(2, 6)
    stacks, dealer = [rng.randint(20, 8000) for _ in range(n)], rng.randrange(n)
    hand, steps = Hand(stacks, dealer), []
    while not hand.finished:
        legal, limits = hand.legal_moves(), hand.raise_range()
        move = rng.choice([*legal, "c"])  # call more often, for longer hands
        total = 0
        if move == "r":
            total = rng.choice([limits[0], rng.randint(*limits), limits[1]])
        steps.append([hand.turn, hand.round, "".join(legal), *limits, move, total])
        hand.play(move, total)
    scores = [rng.randint(1, 3) for _ in range(n)]  # many ties
    return {"stacks": stacks, "dealer": dealer, "steps": steps, "paid": hand.paid,
            "scores": scores, "won": hand.payout(scores)}


def tree_lines(root):
    """One line of text per betting situation, in the order of the strategy file."""
    for node in walk(root):
        yield f"{node.name}|{''.join(node.moves)}|{node.player}|{node.paid}".replace(" ", "")
    for key in sorted(FLOPS):
        for node in walk(FLOPS[key]):
            end = [list(p) for p in node.profit] if node.finished else ""
            yield f"{node.name}|{''.join(node.moves)}|{node.player}|{end}".replace(" ", "")


if __name__ == "__main__":
    rng = Random(4)
    pairs = []  # two hands on the same board: 1 if the first wins, 0 tie, -1 loses
    for _ in range(3000):
        cards = rng.sample(DECK, 9)
        a, b = score(cards[:2] + cards[4:]), score(cards[2:4] + cards[4:])
        pairs.append([" ".join(cards), a[0], (a > b) - (a < b)])
    draws, chances = [], []
    for _ in range(1500):
        cards = rng.sample(DECK, rng.choice([5, 6]))
        draws.append([" ".join(cards), strong_draw(cards[:2], cards[2:])])
    for _ in range(40):
        cards, opponents = rng.sample(DECK, 2 + rng.choice([0, 3, 4, 5])), rng.randint(1, 5)
        chances.append([" ".join(cards), opponents,
                        round(equity(cards[:2], opponents, cards[2:], deals=20_000, rng=rng), 4)])

    root = build_tree()
    lines = list(tree_lines(root))
    trained = load_state(STATE6_FILE)[1]
    policy = make_policy(trained)
    spots = []
    for name, moves in rng.sample(list(all_spots(root)), 3000):
        visits = trained[name].visits if name in trained else 0
        practice = "never" if visits == 0 else "little" if visits < ENOUGH else "enough"
        spots.append([name, practice, [round(p, 4) for p in policy.get(name, [0] * moves)]])

    OUT.write_text(json.dumps({
        "pairs": pairs, "draws": draws, "equity": chances,
        "hands": [random_hand(rng) for _ in range(1500)],
        "tree": {"lines": len(lines),
                 "sha256": hashlib.sha256("\n".join(lines).encode()).hexdigest()},
        "spots": spots}) + "\n")
    print(f"wrote {OUT.name}: {OUT.stat().st_size / 1e6:.1f} MB, {len(lines):,} betting lines")
