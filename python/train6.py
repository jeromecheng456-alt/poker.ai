# CFR for 6-player hold'em, following a few betting lines per deal instead of all of them.
# A "spot" is all a player knows: the betting so far and their own hand group.
import json
import pickle
import sys
from pathlib import Path
from random import Random
from time import perf_counter

from deals6 import DEALS6_FILE
from regret import get_strategy
from tree6 import build_tree

POLICY6_FILE = Path(__file__).parent / "data" / "policy6.json"
STATE6_FILE = POLICY6_FILE.with_name("train6_state.pkl")  # to continue training later
# How often the others make each move in average_pass. Never changes during training.
FIXED = {"f": 5, "c": 3, "p": 2, "q": 1, "h": 1, "a": 1}


class Spot:
    __slots__ = ("regret", "total", "visits")

    def __init__(self, moves):
        self.regret = [0.0] * moves
        self.total = [0.0] * moves  # adds up to the average strategy
        self.visits = 0             # how often the regrets here were updated


def find_spot(spots, node, group):
    name = node.name + " " + group
    if name not in spots:
        spots[name] = Spot(len(node.moves))
    return spots[name]


def final_profit(node, me, ranks):
    """My profit in cents with no more betting. Stacks are equal, so no side pots."""
    if me not in node.alive:
        return -node.paid[me]
    best = max(ranks[p] for p in node.alive)
    if ranks[me] < best:
        return -node.paid[me]
    winners = sum(ranks[p] == best for p in node.alive)
    return sum(node.paid) / winners - node.paid[me]


def flop_profit(node, me, pair, ranks):
    """My profit at the end of a 2-player flop game."""
    first, second = ranks[pair[0]], ranks[pair[1]]
    result = 0 if first > second else 1 if first == second else 2
    return node.profit[result][pair.index(me)]


def learn_pass(node, me, deal, spots, rng, pair=None):
    """Try all my moves, pick one move for everyone else. Returns my expected cents.

    pair is None before the flop, and the two seats in a 2-player flop game.
    """
    if node.finished:
        if pair:
            return flop_profit(node, me, pair, deal[-1])
        if node.flop is None or me not in node.pair:
            return final_profit(node, me, deal[-1])
        return learn_pass(node.flop, me, deal, spots, rng, node.pair)

    player = pair[node.player] if pair else node.player
    spot = find_spot(spots, node, deal[player][node.round])
    strategy = get_strategy(spot.regret)
    if player != me:
        child = rng.choices(node.children, strategy)[0]
        return learn_pass(child, me, deal, spots, rng, pair)

    values = [-node.paid[me] if move == "f" and not pair  # folded: the rest doesn't matter
              else learn_pass(child, me, deal, spots, rng, pair)
              for move, child in zip(node.moves, node.children)]
    average = sum(p * v for p, v in zip(strategy, values))
    for i, value in enumerate(values):
        spot.regret[i] += value - average
    spot.visits += 1
    return average


def average_pass(node, me, deal, spots, rng, pair=None, reach=1.0):
    """Add my strategy to the totals, weighted by my own chance of getting here (reach).

    The others play fixed random moves, not their strategies. Otherwise deals where they
    happen to come here often would count more, which is wrong with 3 or more players.
    """
    if node.finished:
        if pair is None and node.flop and me in node.pair:
            average_pass(node.flop, me, deal, spots, rng, node.pair, reach)
        return
    player = pair[node.player] if pair else node.player
    if player != me:
        weights = [FIXED[move] for move in node.moves]
        child = rng.choices(node.children, weights)[0]
        average_pass(child, me, deal, spots, rng, pair, reach)
        return
    spot = find_spot(spots, node, deal[me][node.round])
    for i, chance in enumerate(get_strategy(spot.regret)):
        if chance > 0:
            spot.total[i] += reach * chance
            if node.moves[i] != "f":
                average_pass(node.children[i], me, deal, spots, rng, pair, reach * chance)


def train(deals, spots, rng, root, players=6):
    """Learn from the deals. Use the same spots again to continue."""
    for deal in deals:
        for me in range(players):
            learn_pass(root, me, deal, spots, rng)
        for me in range(players):
            average_pass(root, me, deal, spots, rng)


def make_policy(spots):
    """The average strategy. Spots with no average yet use their latest strategy."""
    return {name: get_strategy(spot.total if sum(spot.total) > 0 else spot.regret)
            for name, spot in spots.items()}


def save_state(file, done, spots):
    plain = {name: (s.regret, s.total, s.visits) for name, s in spots.items()}
    new = file.with_suffix(".new")  # so a crash while saving cannot ruin the old file
    with open(new, "wb") as f:
        pickle.dump((done, plain), f)
    new.replace(file)


def load_state(file):
    """How many deals were trained so far, and the spots."""
    with open(file, "rb") as f:
        done, plain = pickle.load(f)
    spots = {}
    for name, (regret, total, visits) in plain.items():
        spot = spots[name] = Spot(len(regret))
        spot.regret, spot.total, spot.visits = regret, total, visits
    return done, spots


def rare_share(root, spots, policy, deals, rng):
    """Six copies of the bot play the deals: how many of their choices are at spots
    trained under 100 times?"""
    rare = choices = 0
    for deal in deals:
        node, pair = root, None
        while not node.finished or getattr(node, "flop", None):
            if node.finished:
                node, pair = node.flop, node.pair
            player = pair[node.player] if pair else node.player
            name = node.name + " " + deal[player][node.round]
            choices += 1
            rare += name not in spots or spots[name].visits < 100
            chances = policy.get(name, [1] * len(node.moves))
            node = rng.choices(node.children, chances)[0]
    return rare / choices


def report(spots):
    """First player to act: how often each hand folds, calls, raises, goes all-in."""
    for hand in ["AA", "AKs", "77", "T9s", "72o"]:
        spot = spots.get(" " + hand)
        if spot:
            chances = " ".join(f"{m} {p:.0%}" for m, p in zip("fcpa", get_strategy(spot.total)))
            print(f"    {hand}: {chances}  ({spot.visits:,} visits)")


if __name__ == "__main__":
    # python train6.py 100000           start again with this many deals
    # python train6.py 100000 continue  train this many more
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    begin, spots = load_state(STATE6_FILE) if "continue" in sys.argv else (0, {})
    deals = json.loads(DEALS6_FILE.read_text())
    root, rng = build_tree(), Random(begin + 1)
    end = begin + count
    step = max(1, min(count // 5, 1_000_000))
    start = perf_counter()
    for first in range(begin, end, step):
        done = min(first + step, end)
        train((deals[i % len(deals)] for i in range(first, done)), spots, rng, root)
        policy = make_policy(spots)
        rare = rare_share(root, spots, policy, deals[:20_000], rng)
        print(f"{done:,} deals, {perf_counter() - start:.0f} s, {len(spots):,} spots, "
              f"{rare:.1%} of choices at rarely trained spots", flush=True)
        report(spots)
        POLICY6_FILE.write_text(json.dumps(policy))
        save_state(STATE6_FILE, done, spots)
