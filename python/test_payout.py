import random
from fractions import Fraction

from cards import DECK, score
from holdem import BUY_IN, Hand


def result(paid, folded, scores, dealer=0):
    """Payout for a finished hand, given what each player put in."""
    hand = Hand([BUY_IN] * len(paid), dealer)
    hand.paid = list(paid)
    hand.folded = [p in folded for p in range(len(paid))]
    return hand.payout(scores)


# The two side pots worked out by hand (seats A, B, C, D).
assert result([1000, 3000, 3000], [], [3, 2, 1]) == [3000, 4000, 0]
assert result([1000, 2500, 4000, 4000], [3], [2, 2, 1, 9]) == [2000, 6500, 3000, 0]

assert result([300, 300, 50], [1, 2], [None] * 3) == [650, 0, 0]  # all others folded
assert result([5000, 3000], [], [1, 2]) == [2000, 6000]           # extra $20 is returned
assert result([500, 500, 500], [], [7, 7, 7]) == [500, 500, 500]  # three-way tie
# Odd cent goes to the first winner left of the dealer.
assert result([25, 100, 100], [0], [0, 5, 5], dealer=0) == [0, 113, 112]
assert result([25, 100, 100], [0], [0, 5, 5], dealer=1) == [0, 112, 113]


def cent_by_cent(hand, scores):
    """Slow second method: share out the pot one cent of depth at a time."""
    won = [Fraction(0)] * hand.n
    for depth in range(1, max(hand.paid) + 1):
        payers = [p for p in range(hand.n) if hand.paid[p] >= depth]
        can_win = [p for p in payers if not hand.folded[p]]
        best = max(scores[p] for p in can_win)
        winners = [p for p in can_win if scores[p] == best]
        for p in winners:
            won[p] += Fraction(len(payers), len(winners))
    return won


# Whole random hands with real cards: both methods agree, apart from odd cents.
rng = random.Random(1)
side_pots = 0
for _ in range(10_000):
    stacks = [rng.randint(1, 600) for _ in range(rng.randint(2, 6))]
    hand = Hand(stacks, dealer=rng.randrange(len(stacks)))
    while not hand.finished:
        moves = hand.legal_moves()
        move = rng.choice([m for m in moves if m != "f"] * 3 + moves)  # fold less often
        if move == "r":
            hand.play("r", rng.randint(*hand.raise_range()))
        else:
            hand.play(move)
    cards = rng.sample(DECK, 5 + 2 * hand.n)
    board = cards[:5]
    scores = [score(board + cards[5 + 2 * p:7 + 2 * p]) for p in range(hand.n)]
    won = hand.payout(scores)
    assert sum(hand.stacks) + sum(won) == sum(stacks)
    layers = {hand.paid[p] for p in range(hand.n) if not hand.folded[p]}
    side_pots += len(layers) > 1
    for fast, slow in zip(won, cent_by_cent(hand, scores)):
        assert abs(fast - slow) < hand.n * len(layers), (hand.paid, scores)
print(f"10,000 random hands, {side_pots:,} with side pots or money returned.")
print("All payout tests pass.")
