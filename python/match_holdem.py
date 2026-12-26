# Plays the trained hold'em bot against four simple bots on new random deals.
# Each deal counts every betting line exactly, so only the cards are left to luck.
import json
import sys
from pathlib import Path
from statistics import mean, stdev

from cards import RANKS
from groups import prepare
from train_holdem import POLICY_FILE, TREE, expected_value
from tree import walk

TEST_FILE = Path(__file__).parent / "data" / "test_deals.json"
HANDS = [high + low + kind for i, high in enumerate(RANKS) for j, low in enumerate(RANKS)
         for kind in (["s", "o"] if i > j else [""] if i == j else [])]
GROUPS = [str(tenth) + draw for tenth in range(10) for draw in ("", "d")]


def rule_move(node, group):
    """A careful player: bets good hands, calls with fair ones, never bluffs."""
    facing_all_in = node.name.endswith("a")
    if node.round == 0:
        pair = len(group) == 2
        good = pair or group[0] == "A" or group[1] in "TJQKA"  # the second card is the lower one
        fair = True
        great = (pair and group[0] in "9TJQKA") or group[:2] in ("AK", "AQ")
    else:
        good = int(group[0]) >= 7
        fair = int(group[0]) >= 5 or group.endswith("d")
        great = int(group[0]) >= 8
    if facing_all_in:
        return "c" if great else "f"
    if good:
        return "h" if "h" in node.moves else "c"
    return "c" if fair or "f" not in node.moves else "f"


def make_policy(choose):
    """Turn a function that picks one move into a policy for every spot."""
    return {node.name + " " + group: [float(move == choose(node, group)) for move in node.moves]
            for node in walk(TREE) if not node.finished
            for group in (HANDS if node.round == 0 else GROUPS)}


BOTS = {
    "random": {},  # a spot that is not in the policy is played at random
    "always call": make_policy(lambda node, group: "c"),
    "always all-in": make_policy(lambda node, group: "a" if "a" in node.moves else "c"),
    "rule bot": make_policy(rule_move),
}
LOWEST = {"random": 0, "always call": 0, "always all-in": -5, "rule bot": -5}  # cents per hand


def match(bot, opponent, deals):
    """The bot's average cents per hand, and the margin of error (95%)."""
    results = []
    for first, second, result in deals:
        as_dealer = expected_value(bot, opponent, TREE, [first, second], result)
        as_blind = -expected_value(opponent, bot, TREE, [first, second], result)
        results.append((as_dealer + as_blind) / 2)
    return mean(results), 1.96 * stdev(results) / len(results) ** 0.5


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    if not TEST_FILE.exists() or len(json.loads(TEST_FILE.read_text())) < count:
        TEST_FILE.write_text(json.dumps(prepare(count, "test")))
    deals = json.loads(TEST_FILE.read_text())[:count]
    policy = json.loads(POLICY_FILE.read_text())
    print(f"{len(deals):,} new deals, both seats, cents per hand:")
    for name, opponent in BOTS.items():
        average, margin = match(policy, opponent, deals)
        verdict = "pass" if average - margin > LOWEST[name] else "NOT PASSED"
        print(f"  {name:14} {average:+8.1f} +/- {margin:.1f}  {verdict}", flush=True)
