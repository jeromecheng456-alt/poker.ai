# Every betting line for the 6-player bot, built once from holdem.py.
# Preflop moves: "f" fold, "c" check or call, "p" full pot raise (one per hand), "a" all-in.
# With 2 players on the flop, play goes on in a smaller game with the moves of tree.py.
# With 3 or more there is no more betting: the best hand wins.
from copy import deepcopy

from holdem import BUY_IN, ROUNDS, Hand
from tree import raise_totals

FLOPS = {}  # (pot, money left): the betting after the flop, shared by all lines that get there


class Preflop:
    """One point before the flop: a player has to choose, or the preflop betting is over."""

    def __init__(self, hand, name):
        self.name = name
        self.round = 0
        self.hand = hand
        self.paid = hand.paid
        self.alive = [p for p in range(hand.n) if not hand.folded[p]]
        self.finished = hand.finished or hand.round > 0
        self.player = None if self.finished else hand.turn
        self.moves = []
        self.children = []
        self.flop = None    # the 2-player game that follows, if there is one
        self.pair = None    # its two seats, first to act first

    def profits(self, scores):
        """Every player's profit in cents when there is no more betting."""
        return [won - paid for won, paid in zip(self.hand.payout(scores), self.hand.paid)]


class Postflop:
    """One point after the flop. Player 0 is the first to act, player 1 the other one."""

    def __init__(self, hand, name, pair):
        self.name = name
        self.round = hand.round
        self.finished = hand.finished
        self.player = None if hand.finished else pair.index(hand.turn)
        self.moves = []
        self.children = []
        if hand.finished:  # both players' profit if player 0 wins, ties, loses
            self.profit = tuple(self.both(hand, pair, *s) for s in [(1, 0), (0, 0), (0, 1)])

    @staticmethod
    def both(hand, pair, first, second):
        scores = [0] * hand.n
        scores[pair[0]], scores[pair[1]] = first, second
        won = hand.payout(scores)
        return tuple(won[p] - hand.paid[p] for p in pair)


def pot_raise(hand, raised):
    """The raises the bot knows preflop, as {total: letter}."""
    smallest, all_in = hand.raise_range()
    totals = {}
    if not raised:
        total = max(smallest, hand.high + sum(hand.paid) + hand.to_call(hand.turn))
        if total < 0.8 * all_in:  # bigger than that is played as all-in
            totals[total] = "p"
    totals[all_in] = "a"
    return totals


def next_hands(hand, raises):
    """Each move the bot knows here: its letter, the hand after it, and if it was a raise."""
    options = [(m, m, None) for m in hand.legal_moves() if m != "r"]
    if "r" in hand.legal_moves():
        options += [(letter, "r", total) for total, letter in raises.items()]
    for letter, move, total in options:
        after = deepcopy(hand)
        after.play(move, total)
        yield letter, after, move == "r"


def build_flop(hand, name, pair, raised=False):
    node = Postflop(hand, name, pair)
    if hand.finished:
        return node
    for letter, after, is_raise in next_hands(hand, raise_totals(hand, raised)):
        new_round = after.round != hand.round
        node.moves.append(letter)
        node.children.append(build_flop(after, name + letter + "/" * new_round, pair,
                                        not new_round and (raised or is_raise)))
    return node


def build_tree(hand=None, name="", raised=False):
    """The node for this point before the flop, with everything that can follow it."""
    hand = hand or Hand([BUY_IN] * 6)
    node = Preflop(hand, name)
    if not node.finished:
        for letter, after, is_raise in next_hands(hand, pot_raise(hand, raised)):
            node.moves.append(letter)
            node.children.append(build_tree(after, name + letter, raised or is_raise))
    elif not hand.finished and hand.folded.count(False) == 2:
        first = hand.turn
        node.pair = (first, hand.others(first)[0])
        pot, left = sum(hand.paid), hand.stacks[first]
        if (pot, left) not in FLOPS:
            FLOPS[pot, left] = build_flop(hand, f"{pot},{left}:", node.pair)
        node.flop = FLOPS[pot, left]
    return node


def walk(node):
    """This node and every node after it, without going into the 2-player flop games."""
    yield node
    for child in node.children:
        yield from walk(child)


if __name__ == "__main__":
    nodes = list(walk(build_tree()))
    ends = [n for n in nodes if n.finished]
    print(f"preflop: {len(nodes) - len(ends):,} situations, {len(ends):,} ways to end")
    print(f"{sum(n.flop is not None for n in ends)} lines reach a 2-player flop, "
          f"which are only {len(FLOPS)} different games")
    later = [n for flop in FLOPS.values() for n in walk(flop) if not n.finished]
    for number in (1, 2, 3):
        print(f"{ROUNDS[number]}: {sum(n.round == number for n in later):,} situations")
