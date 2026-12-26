import random

from holdem import BUY_IN, Hand


def play(hand, moves):
    """Play moves like "f c r300"."""
    for move in moves.split():
        if move[0] == "r":
            hand.play("r", int(move[1:]))
        else:
            hand.play(move)
    return hand


# 6 players, dealer in seat 0: blinds in seats 1 and 2, seat 3 starts.
hand = Hand([BUY_IN] * 6)
assert hand.paid == [0, 50, 100, 0, 0, 0] and hand.turn == 3
assert hand.legal_moves() == ["f", "c", "r"]
assert hand.raise_range() == (200, 5000)
play(hand, "r300 f f f f")
assert hand.turn == 2 and hand.raise_range()[0] == 500  # last raise was 200 more
play(hand, "c")
assert hand.round == 1 and hand.turn == 2               # first player left of the dealer
assert hand.paid == [0, 50, 300, 300, 0, 0]
assert hand.legal_moves() == ["c", "r"]                 # nothing to call: no fold

# Everyone calls: the big blind still gets a turn.
hand = play(Hand([BUY_IN] * 3), "c c")
assert hand.round == 0 and hand.turn == 2 and hand.legal_moves() == ["c", "r"]
play(hand, "c")
assert hand.round == 1 and hand.turn == 1

# 2 players: the dealer acts first before the flop, last after it.
hand = Hand([BUY_IN] * 2)
assert hand.paid == [50, 100] and hand.turn == 0
play(hand, "c c")
assert hand.round == 1 and hand.turn == 1
play(hand, "c c c c c c")
assert hand.finished and hand.round == 3

# Everyone folds to the big blind.
hand = play(Hand([BUY_IN] * 3), "f f")
assert hand.finished and hand.folded == [True, True, False]

# A small all-in does not let players raise again.
hand = play(Hand([BUY_IN, BUY_IN, 1500]), "c c c r1000")   # seat 1 bets 1000 on the flop
assert hand.turn == 2
play(hand, "r1400 c")                                      # seat 2 all-in, only 400 more
assert hand.turn == 1 and hand.legal_moves() == ["f", "c"]
# A full raise does.
hand = play(Hand([BUY_IN, BUY_IN, 2100]), "c c c r1000 r2000 c")
assert hand.turn == 1 and hand.legal_moves() == ["f", "c", "r"]
assert hand.raise_range()[0] == 3000
# Two small all-ins that add up to a full raise do too.
hand = play(Hand([2200, BUY_IN, 1700, BUY_IN]), "c c c c r1000 r1600 c r2100")
assert hand.turn == 1 and "r" in hand.legal_moves()

# All-in and a call: no more betting.
hand = play(Hand([BUY_IN, 3000]), "r5000 c")
assert hand.finished and hand.stacks == [0, 0]
# No raise when the only other player is all-in.
hand = play(Hand([BUY_IN, 3000]), "c r3000")
assert hand.legal_moves() == ["f", "c"]
# Big blind all-in for 30: the small blind has already covered it.
assert Hand([BUY_IN, 30]).finished

# Random hands: money never appears or disappears, and the bets match at the end.
rng = random.Random(1)
showdowns = 0
for _ in range(50_000):
    stacks = [rng.choice([rng.randint(1, 300), rng.randint(1, 20_000), BUY_IN])
              for _ in range(rng.randint(2, 6))]
    hand = Hand(stacks, dealer=rng.randrange(len(stacks)))
    while not hand.finished:
        move = rng.choice(hand.legal_moves())
        if move == "r":
            smallest, biggest = hand.raise_range()
            hand.play("r", rng.choice([smallest, biggest, rng.randint(smallest, biggest)]))
        else:
            hand.play(move)
        assert min(hand.stacks) >= 0
        assert [s + p for s, p in zip(hand.stacks, hand.paid)] == stacks
    left = [p for p in range(hand.n) if not hand.folded[p]]
    assert left
    if len(left) > 1:
        showdowns += 1
        most = max(hand.paid[p] for p in left)
        for p in left:  # everyone still in has matched the biggest bet or is all-in
            assert hand.paid[p] == most or hand.stacks[p] == 0
print(f"50,000 random hands, {showdowns:,} reached a showdown.")
print("All betting tests pass.")
