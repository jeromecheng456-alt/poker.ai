# The training is checked on games small enough to know the answer.
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from holdem import BUY_IN
from train6 import (Spot, average_pass, final_profit, load_state, make_policy, save_state,
                    train)
from tree6 import build_tree, walk


class Kuhn:
    """Kuhn poker for 2 or 3 players as a tree. "c" check or call, "a" bet 1, "f" fold."""
    round = 0
    flop = None

    def __init__(self, n, name="", paid=None, folded=()):
        self.name = name
        self.paid = paid or [1] * n
        self.alive = [p for p in range(n) if p not in folded]
        turn = len(name)
        bet_at = name.find("a")
        self.finished = turn == (n if bet_at < 0 else bet_at + n)
        self.player = turn % n
        self.moves, self.children = [], []
        if not self.finished:
            for move in ("ca" if bet_at < 0 else "fc"):
                after = list(self.paid)
                after[self.player] += move == "a" or (move == "c" and bet_at >= 0)
                out = (*folded, self.player) if move == "f" else folded
                self.moves.append(move)
                self.children.append(Kuhn(n, name + move, after, out))


def kuhn_deals(count, rng):
    for _ in range(count):
        cards = rng.sample([0, 1, 2], 2)
        yield [["JQK"[card]] for card in cards] + [cards]


# 1. The same training finds the known Kuhn answer.
spots = {}
train(kuhn_deals(300_000, Random(1)), spots, Random(2), Kuhn(2), players=2)
policy = make_policy(spots)
jack, king = policy[" J"][1], policy[" K"][1]
assert jack < 0.36 and abs(king - 3 * jack) < 0.08, (jack, king)
assert policy["a J"][0] > 0.99 and policy["a K"][1] > 0.99
assert abs(policy["a Q"][1] - 1 / 3) < 0.04 and abs(policy["c J"][1] - 1 / 3) < 0.04


def value(node, deal):
    if node.finished:
        return final_profit(node, 0, deal[-1])
    chances = policy[node.name + " " + deal[node.player][0]]
    return sum(p * value(child, deal) for p, child in zip(chances, node.children))


every = [[["JQK"[a]], ["JQK"[b]], [a, b]] for a in range(3) for b in range(3) if a != b]
game_value = sum(value(Kuhn(2), deal) for deal in every) / 6
assert abs(game_value + 1 / 18) < 0.01, game_value
print(f"Kuhn: J bets {jack:.2f}, K bets {king:.2f}, player 1 gets {game_value:.3f}")

# 2. The average with 3 players. The players switch between two strategies every deal.
# Numbers are the chance of the second move, bet or call.
A = {"": 0.1, "c": 0.9, "a": 0.5, "cc": 0.5, "cca": 0.8}
B = {"": 0.8, "c": 0.2, "a": 0.5, "cc": 0.5, "cca": 0.1}
three = Kuhn(3)
deal = [["x"], ["x"], ["x"], [0, 0, 0]]
spots, rng = {}, Random(3)
shortcut = [0.0, 0.0]  # what you get by adding up strategies at the spots play visits
for i in range(200_000):
    now = (A, B)[i % 2]
    for node in walk(three):
        if not node.finished:
            bet = now.get(node.name, 0.5)
            spots.setdefault(node.name + " x", Spot(2)).regret = [1 - bet, bet]
    for me in range(3):
        average_pass(three, me, deal, spots, rng)
    if rng.random() > now[""]:  # player 0 checks, so player 1 gets to spot "c"
        shortcut[0] += 1
        shortcut[1] += now["c"]
policy = make_policy(spots)
# Player 1's own chance of reaching "c" is always 1, so it is the plain average of 0.9 and 0.2.
assert abs(policy["c x"][1] - 0.55) < 0.01, policy["c x"]
# Player 0 reaches "cca" by checking first: 0.9 of the time in A and 0.2 in B.
right = (0.9 * 0.8 + 0.2 * 0.1) / (0.9 + 0.2)
assert abs(policy["cca x"][1] - right) < 0.01, (policy["cca x"], right)
assert abs(shortcut[1] / shortcut[0] - 0.55) > 0.1  # so this test does catch the mistake
print(f"3 players: average {policy['c x'][1]:.2f}, right is 0.55, "
      f"the shortcut gives {shortcut[1] / shortcut[0]:.2f}")

# 3. The quick profit formula agrees with holdem.py, apart from who gets an odd cent.
root, rng = build_tree(), Random(4)
ends = [node for node in walk(root) if node.finished and not node.flop]
for node in ends:
    ranks = [rng.randrange(3) for _ in range(6)]
    for p, exact in enumerate(node.profits(ranks)):
        quick = final_profit(node, p, ranks)
        assert abs(quick - exact) < 6 and abs(quick) <= 5 * BUY_IN
        if ranks.count(max(ranks[a] for a in node.alive)) == 1:
            assert quick == exact

# 4. Saved training comes back exactly the same.
with TemporaryDirectory() as folder:
    file = Path(folder) / "state.pkl"
    save_state(file, 123, spots)
    done, again = load_state(file)
assert done == 123 and again.keys() == spots.keys()
for name, spot in spots.items():
    other = again[name]
    assert (spot.regret, spot.total, spot.visits) == (other.regret, other.total, other.visits)

print("All 6-player training tests pass.")
