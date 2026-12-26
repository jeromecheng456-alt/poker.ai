from collections import Counter

from tree import build_tree, walk

root = build_tree()
nodes = {node.name: node for node in walk(root)}
spots = [node for node in nodes.values() if not node.finished]
ends = [node for node in nodes.values() if node.finished]

# The counts in the spec: preflop, flop, turn, river.
per_round = Counter(node.round for node in spots)
assert [per_round[r] for r in range(4)] == [8, 32, 152, 752]
assert len(spots) == 944 and len(ends) == 1570

# Preflop 1/4 pot is too small, so it becomes the same $2 raise as half pot.
assert root.player == 0 and root.moves == ["f", "c", "h", "a"]
assert nodes["h"].moves == ["f", "c", "a"]      # one sized raise used up, all-in still allowed
assert nodes["a"].moves == ["f", "c"]
assert nodes["c"].moves == ["c", "h", "a"]      # the big blind still gets a turn

# After the flop the other player starts, and the raise is available again.
assert nodes["hc/"].player == 1 and nodes["hc/"].moves == ["c", "q", "h", "a"]
assert nodes["hc/q"].moves == ["f", "c", "a"]

# Profit of player 0 in cents, if player 0 wins, ties, loses. Worked out by hand.
assert nodes["f"].profit == (-50, -50, -50)     # folds the small blind
assert nodes["hf"].profit == (100, 100, 100)    # wins the big blind
assert nodes["ac"].profit == (5000, 0, -5000)
assert nodes["cc/cc/cc/cc"].profit == (100, 0, -100)
# $2 each preflop makes a $4 pot. Half pot is $2, so $4 each and an $8 pot on the turn.
# 1/4 pot is $2 there, and player 1 bets it, then player 0 folds: down $4.
assert nodes["hc/hc/qf"].profit == (-400, -400, -400)

# At a showdown both have paid the same, so a win is worth as much as a loss.
for node in ends:
    win, tie, lose = node.profit
    assert (win == -lose and tie == 0) if node.name[-1] != "f" else win == tie == lose
    assert abs(win) <= 5000

print("All tree tests pass.")
