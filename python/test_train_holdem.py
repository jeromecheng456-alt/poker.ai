from train_holdem import TREE, expected_value, probabilities, train
from tree import walk

nodes = {node.name: node for node in walk(TREE)}

# A made-up world with one deal, where player 0 always wins. Player 1 should learn to
# fold to an all-in, and player 0 should never fold. Worth the big blind: $1.
strong, weak = ["AA", "9", "9", "9"], ["72o", "0", "0", "0"]
policy = train([[strong, weak, 0]] * 2000)
assert probabilities(policy, nodes["a"], weak)[0] > 0.99    # moves: fold, call
assert probabilities(policy, TREE, strong)[0] < 0.01        # moves: fold, call, half, all-in
assert abs(expected_value(policy, policy, TREE, [strong, weak], 0) - 100) < 3

# The other way round player 0 should fold and lose only the small blind: 50 cents.
policy = train([[weak, strong, 2]] * 2000)
assert abs(expected_value(policy, policy, TREE, [weak, strong], 2) + 50) < 3

# A spot the bot has never seen is played at random.
assert probabilities({}, nodes["a"], weak) == [0.5, 0.5]

# Every learned strategy adds up to 100%.
assert all(abs(sum(chances) - 1) < 1e-9 for chances in policy.values())

print("All hold'em training tests pass.")
