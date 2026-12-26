# CFR for 2-player hold'em. Same loop as Leduc, but on random deals instead of every deal.
# All values are player 0's cents. A "policy" maps a spot to move probabilities.
import json
import sys
from pathlib import Path
from time import perf_counter

from groups import DEALS_FILE
from regret import get_strategy
from tree import build_tree, walk

TREE = build_tree()
POLICY_FILE = Path(__file__).parent / "data" / "policy.json"


def spot_name(node, groups):
    """All the bot knows: the betting so far and its hand group on this round."""
    return node.name + " " + groups[node.round]


def play(node, groups, result, reach, regrets, totals):
    """One CFR pass over a single deal. Returns player 0's expected cents."""
    if node.finished:
        return node.profit[result]
    if reach[0] == 0 and reach[1] == 0:
        return 0  # neither player ever gets here, so nothing to learn

    player = node.player
    spot = spot_name(node, groups[player])
    if spot not in regrets:
        regrets[spot] = [0.0] * len(node.moves)
        totals[spot] = [0.0] * len(node.moves)
    regret, total = regrets[spot], totals[spot]
    strategy = get_strategy(regret)

    values = []
    for child, probability in zip(node.children, strategy):
        next_reach = reach.copy()
        next_reach[player] *= probability
        values.append(play(child, groups, result, next_reach, regrets, totals))
    average = sum(p * v for p, v in zip(strategy, values))

    sign = 1 if player == 0 else -1  # player 1 wants player 0's cents to be low
    for i in range(len(values)):
        regret[i] += reach[1 - player] * sign * (values[i] - average)
        total[i] += reach[player] * strategy[i]
    return average


def train(deals, regrets=None, totals=None):
    """Run CFR over the deals and return the average policy.

    Pass the same regrets and totals again to continue where the last call stopped.
    """
    regrets = {} if regrets is None else regrets
    totals = {} if totals is None else totals
    for first, second, result in deals:
        play(TREE, [first, second], result, [1, 1], regrets, totals)
    return {spot: get_strategy(total) for spot, total in totals.items()}


def probabilities(policy, node, groups):
    """The policy at this node. A spot it has never seen is played at random."""
    return policy.get(spot_name(node, groups), [1 / len(node.moves)] * len(node.moves))


def expected_value(policy0, policy1, node, groups, result):
    """Player 0's expected cents on one deal when each player follows their own policy."""
    if node.finished:
        return node.profit[result]
    policy = (policy0, policy1)[node.player]
    chances = probabilities(policy, node, groups[node.player])
    return sum(p * expected_value(policy0, policy1, child, groups, result)
               for child, p in zip(node.children, chances) if p > 0)


if __name__ == "__main__":
    passes = int(sys.argv[1]) if len(sys.argv) > 1 else 1  # times through all the deals
    deals = json.loads(DEALS_FILE.read_text())
    facing_all_in = next(node for node in walk(TREE) if node.name == "a")
    regrets, totals = {}, {}
    start = perf_counter()
    done = 0
    for _ in range(passes):
        for first in range(0, len(deals), 20_000):
            batch = deals[first:first + 20_000]
            policy = train(batch, regrets, totals)
            done += len(batch)
            calls = {hand: probabilities(policy, facing_all_in, [hand])[1]
                     for hand in ["AA", "AKo", "77", "QJs", "72o"]}
            print(f"{done:,} deals, {perf_counter() - start:.0f} s, {len(policy):,} spots. "
                  "Calls an all-in:", ", ".join(f"{h} {c:.0%}" for h, c in calls.items()),
                  flush=True)
    POLICY_FILE.write_text(json.dumps(policy))
