from random import Random

from holdem import BUY_IN, Hand
from tree import raise_totals
from tree6 import FLOPS, build_tree, walk

root = build_tree()
nodes = {node.name: node for node in walk(root)}
spots = [node for node in nodes.values() if not node.finished]
ends = [node for node in nodes.values() if node.finished]
two_left = [node for node in ends if node.flop]

# The count in the spec. 191 of the endings are flops with exactly 2 players.
assert len(spots) == 6068
assert len(two_left) == 191
assert len({id(node.flop) for node in two_left}) == len(FLOPS)

# Seat 0 deals, 1 is the small blind, 2 the big blind, so seat 3 starts.
assert root.player == 3 and root.moves == ["f", "c", "p", "a"]
assert nodes["p"].moves == ["f", "c", "a"]      # the one pot raise is used up
assert nodes["a"].moves == ["f", "c"]
assert nodes["ccccc"].player == 2 and nodes["ccccc"].moves == ["c", "p", "a"]

# Pot raises: $1 bet + $1.50 pot + $1 owed = $3.50. After one call the pot is $2.50: $4.50.
assert nodes["pfffff"].hand.paid == [0, 50, 100, 350, 0, 0]
assert nodes["cpfffff"].hand.paid == [0, 50, 100, 100, 450, 0]

# Everyone folds to the big blind, who wins the small blind.
assert nodes["fffff"].profits([0] * 6) == [0, -50, 50, 0, 0, 0]
# Three players see the flop: no more betting, best hand wins the $11 pot.
three = nodes["pcfffc"]
assert three.flop is None
assert three.profits([0, 0, 5, 9, 7, 0]) == [0, -50, -350, 750, -350, 0]
# The last hand is better, but seat 3 folded, so it cannot win.
assert nodes["fpcffc"].profits([0, 0, 5, 9, 7, 6]) == [0, -50, -350, 0, 750, -350]

# Seat 3 raises, only the big blind calls: $7.50 pot. Same game if seat 4 raises instead.
assert nodes["pffffc"].pair == (2, 3) and nodes["fpfffc"].pair == (2, 4)
flop = nodes["pffffc"].flop
assert flop is nodes["fpfffc"].flop
assert flop.player == 0 and flop.round == 1 and flop.moves == ["c", "q", "h", "a"]
lines = {node.name: node for node in walk(flop)}
start = flop.name
# Profits are (first player, second player) if the first player wins, ties, loses.
assert lines[start + "cc/cc/cc"].profit == ((400, -350), (25, 25), (-350, 400))
assert lines[start + "qf"].profit == ((400, -350),) * 3
assert lines[start + "ac"].profit == ((5050, -5000), (25, 25), (-5000, 5050))

# All names are different, or two spots would share one strategy by accident.
names = [node.name for tree in [root, *FLOPS.values()] for node in walk(tree)]
assert len(names) == len(set(names))


def replay(rng):
    """Play one random line in the tree and in holdem.py side by side."""
    hand, node, raised = Hand([BUY_IN] * 6), root, False
    pair = range(6)  # which seat each player number in the tree means
    while True:
        if node.finished:
            if hasattr(node, "profit"):  # the end of a 2-player flop game
                assert hand.finished
                for profit, order in zip(node.profit, [(1, 0), (0, 0), (0, 1)]):
                    scores = [9] * 6  # folded players' scores must not matter
                    scores[pair[0]], scores[pair[1]] = order
                    won = hand.payout(scores)
                    assert profit == tuple(won[p] - hand.paid[p] for p in pair)
                return True
            if node.flop is None:
                assert hand.finished or sum(not f for f in hand.folded) > 2
                scores = [rng.randrange(4) for _ in range(6)]
                won = hand.payout(scores)
                assert node.profits(scores) == [w - p for w, p in zip(won, hand.paid)]
                return False
            pair, node = node.pair, node.flop
        assert hand.turn == pair[node.player] and hand.round == node.round
        letter = rng.choice(node.moves)
        node = node.children[node.moves.index(letter)]
        before = hand.round
        if letter in "fc":
            hand.play(letter)
        elif letter == "p":
            hand.play("r", hand.high + sum(hand.paid) + hand.to_call(hand.turn))
        elif letter == "a":
            hand.play("r", hand.raise_range()[1])
        else:
            totals = {name: total for total, name in raise_totals(hand, raised).items()}
            hand.play("r", totals[letter])
        raised = hand.round == before and (raised or letter in "pqha")


rng = Random(1)
played = sum(replay(rng) for _ in range(50_000))
assert played > 500
print(f"50,000 random lines match holdem.py, {played:,} of them through a 2-player flop.")
print("All 6-player tree tests pass.")
