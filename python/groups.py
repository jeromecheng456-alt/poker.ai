# Puts similar hold'em hands in the same group, so the bot has far fewer spots to learn.
# Preflop: the starting hand, like "AKs". Later: chance of winning in tenths, like "6",
# with "d" added for a strong draw, like "4d".
import json
import sys
from multiprocessing import Pool
from pathlib import Path
from random import Random
from time import perf_counter

from cards import DECK, SUITS, VALUE, score, straight_high
from equity import equity

DEALS_FILE = Path(__file__).parent / "data" / "deals.json"
BATCH = 500  # deals per job


def straight_or_flush(cards):
    suits = [card[1] for card in cards]
    return (max(suits.count(suit) for suit in SUITS) >= 5
            or straight_high(VALUE[card[0]] for card in cards) > 0)


def strong_draw(mine, board):
    """At least 8 unseen cards give me a straight or flush that uses a card of mine."""
    if score(mine + board)[0] >= 4:  # already a straight or better
        return False
    helps = 0
    for card in DECK:
        if card in mine or card in board:
            continue
        shared = [*board, card]
        if straight_or_flush(mine + shared):
            # If the board makes it alone, everyone has it, so mine has to be better.
            if not straight_or_flush(shared) or score(mine + shared) > score(shared):
                helps += 1
    return helps >= 8


def group(mine, board=(), rng=None):
    if not board:
        high, low = sorted(mine, key=lambda card: VALUE[card[0]], reverse=True)
        kind = "" if high[0] == low[0] else "s" if high[1] == low[1] else "o"
        return high[0] + low[0] + kind
    tenth = min(9, int(10 * equity(mine, board=board, deals=200, rng=rng)))
    return str(tenth) + "d" * (len(board) < 5 and strong_draw(mine, board))


def make_deal(rng):
    """One random deal: each player's group on all 4 rounds, and who wins the showdown."""
    cards = rng.sample(DECK, 9)
    hands, board = [cards[:2], cards[2:4]], cards[4:]
    groups = [[group(hand, board[:n], rng) for n in (0, 3, 4, 5)] for hand in hands]
    a, b = (score(hand + board) for hand in hands)
    return [*groups, 0 if a > b else 1 if a == b else 2]


def make_batch(seed):
    rng = Random(seed)
    return [make_deal(rng) for _ in range(BATCH)]


def prepare(count, name="train", job=make_batch):
    """Many deals, using every processor core. The same name always gives the same deals."""
    seeds = [f"{name}-{i}" for i in range(count // BATCH)]
    with Pool() as pool:
        return [deal for batch in pool.imap(job, seeds) for deal in batch]


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    start = perf_counter()
    deals = prepare(count)
    DEALS_FILE.parent.mkdir(exist_ok=True)
    DEALS_FILE.write_text(json.dumps(deals))
    print(f"{len(deals):,} deals saved in {perf_counter() - start:.0f} s, for example:")
    print(deals[0])
