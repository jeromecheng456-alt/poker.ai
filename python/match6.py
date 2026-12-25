# Plays the 6-player bot against five copies of a simple bot on new random deals.
# The bot sits in every seat. All its own moves are counted exactly, so less is left to luck.
import json
import sys
from random import Random
from statistics import mean, stdev

from cards import VALUE
from deals6 import DEALS6_FILE, make_batch
from groups import prepare
from train6 import POLICY6_FILE, final_profit, flop_profit
from tree6 import build_tree


def rule_move(node, group):
    """A careful player: bets good hands, calls with fair ones, never bluffs."""
    if node.round == 0:
        high, low = VALUE[group[0]], VALUE[group[1]]
        pair, suited = high == low, group.endswith("s")
        ten, queen, ace = VALUE["T"], VALUE["Q"], VALUE["A"]
        great = (pair and high >= queen) or group[:2] == "AK"
        if "a" in node.name:    # facing an all-in
            move = "c" if great else "f"
        elif "p" in node.name:  # facing a raise
            fair = (pair and high >= 7) or group[:2] == "AQ" or group in ("AJs", "KQs")
            move = "a" if great else "c" if fair else "f"
        else:
            good = (pair and high >= 8) or (high == ace and low >= ten) or group[:2] == "KQ"
            fair = (pair or low >= ten or (suited and high == ace)
                    or (suited and high - low == 1 and low >= 5))
            move = "p" if good else "c" if fair else "f"
    else:
        tenth = int(group[0])
        if node.name.endswith("a"):
            move = "c" if tenth >= 8 else "f"
        elif tenth >= 7:
            move = "h"
        else:
            move = "c" if tenth >= 5 or group.endswith("d") else "f"
    return move if move in node.moves else "c"  # checks when folding makes no sense


def always(choose):
    """Turn a function that picks one move into chances for every move."""
    def chances(node, group):
        pick = choose(node, group)
        return [float(move == pick) for move in node.moves]
    return chances


def trained(policy):
    """The trained bot. A spot it has never seen is played at random."""
    def chances(node, group):
        return policy.get(node.name + " " + group) or BOTS["random"](node, group)
    return chances


BOTS = {
    "random": lambda node, group: [1 / len(node.moves)] * len(node.moves),
    "always call": always(lambda node, group: "c"),
    "always all-in": always(lambda node, group: "a" if "a" in node.moves else "c"),
    "rule bot": always(rule_move),
}
LOWEST = {"random": 0, "always call": 0, "always all-in": -5, "rule bot": -5}  # cents per hand


def bot_profit(bot, others, node, deal, me, rng=None, pair=None):
    """My expected cents on one deal: all my moves, one sampled move for the others."""
    if node.finished:
        if pair:
            return flop_profit(node, me, pair, deal[-1])
        if node.flop is None or me not in node.pair:
            return final_profit(node, me, deal[-1])
        return bot_profit(bot, others, node.flop, deal, me, rng, node.pair)
    player = pair[node.player] if pair else node.player
    chances = (bot if player == me else others)(node, deal[player][node.round])
    if player == me:
        return sum(p * bot_profit(bot, others, child, deal, me, rng, pair)
                   for child, p in zip(node.children, chances) if p > 0)
    child = (node.children[chances.index(1)] if 1 in chances
             else rng.choices(node.children, chances)[0])
    return bot_profit(bot, others, child, deal, me, rng, pair)


def match(bot, others, root, deals, seed=1):
    """The bot's average cents per hand over all seats, and the margin of error (95%)."""
    rng = Random(seed)
    results = [mean(bot_profit(bot, others, root, deal, me, rng) for me in range(6))
               for deal in deals]
    return mean(results), 1.96 * stdev(results) / len(results) ** 0.5


def test_deals(count, name="test"):
    """Deals that were not used in training, saved. Another name gives a fresh set."""
    file = DEALS6_FILE.with_name(name + "_deals6.json")
    if not file.exists() or len(json.loads(file.read_text())) < count:
        file.write_text(json.dumps(prepare(count, name + "6", make_batch)))
    return json.loads(file.read_text())[:count]


if __name__ == "__main__":
    # python match6.py 100000 fresh   uses a new set of deals called "fresh"
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    deals = test_deals(count, *sys.argv[2:3])
    root, bot = build_tree(), trained(json.loads(POLICY6_FILE.read_text()))
    print(f"{len(deals):,} new deals, all 6 seats, cents per hand:")
    for name, others in BOTS.items():
        average, margin = match(bot, others, root, deals)
        verdict = "pass" if average - margin > LOWEST[name] else "NOT PASSED"
        print(f"  {name:14} {average:+8.1f} +/- {margin:.1f}  {verdict}", flush=True)
