# Random 6-player deals for training, prepared once and saved.
# The hand groups are the ones from step 2 (groups.py).
import json
import sys
from random import Random
from time import perf_counter

from cards import DECK, score
from groups import BATCH, DEALS_FILE, group, prepare

DEALS6_FILE = DEALS_FILE.with_name("deals6.json")


def ranks(scores):
    """Scores as small numbers: 0 is the worst hand, equal hands get the same number."""
    order = sorted(set(scores))
    return [order.index(s) for s in scores]


def make_deal(rng):
    """One random deal: each player's group on all 4 rounds, then who beats who."""
    cards = rng.sample(DECK, 17)
    hands = [cards[2 * p:2 * p + 2] for p in range(6)]
    board = cards[12:]
    groups = [[group(hand, board[:n], rng) for n in (0, 3, 4, 5)] for hand in hands]
    return [*groups, ranks([score(hand + board) for hand in hands])]


def make_batch(seed):
    rng = Random(seed)
    return [make_deal(rng) for _ in range(BATCH)]


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    start = perf_counter()
    deals = prepare(count, "train6", make_batch)
    DEALS6_FILE.parent.mkdir(exist_ok=True)
    DEALS6_FILE.write_text(json.dumps(deals))
    print(f"{len(deals):,} deals saved in {perf_counter() - start:.0f} s, for example:")
    print(deals[0])
