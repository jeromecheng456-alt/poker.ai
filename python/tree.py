# Every betting line in 2-player hold'em with a few bet sizes, built once from holdem.py.
# Moves: "f" fold, "c" check or call, "q" 1/4 pot, "h" half pot, "a" all-in.
# A line is written like "hc/q": half pot raise, call, then a 1/4 pot bet on the flop.
from copy import deepcopy

from holdem import BUY_IN, ROUNDS, Hand

SIZES = {"q": 0.25, "h": 0.5}


class Node:
    """One point in the betting: a player has to choose, or the hand is over."""

    def __init__(self, hand, name):
        self.name = name
        self.round = hand.round
        self.finished = hand.finished
        self.player = hand.turn
        self.moves = []     # letters of the moves allowed here
        self.children = []  # the node each move leads to
        if hand.finished:   # player 0's profit in cents if player 0 wins, ties, loses
            self.profit = tuple(hand.payout(scores)[0] - hand.paid[0]
                                for scores in [(1, 0), (0, 0), (0, 1)])


def raise_totals(hand, raised):
    """The raises the bot knows here, as {total: letter}. Equal totals count once."""
    smallest, all_in = hand.raise_range()
    totals = {}
    if not raised:  # only one sized raise per round
        pot = sum(hand.paid) + hand.to_call(hand.turn)
        for letter, size in SIZES.items():
            total = max(smallest, hand.high + int(size * pot))
            if total < 0.8 * all_in:  # bigger than that is played as all-in
                totals[total] = letter
    totals[all_in] = "a"
    return totals


def build_tree(hand=None, name="", raised=False):
    """The node for this point in the hand, with everything that can follow it."""
    hand = hand or Hand([BUY_IN, BUY_IN])
    node = Node(hand, name)
    if hand.finished:
        return node
    options = [(m, m, None) for m in hand.legal_moves() if m != "r"]
    if "r" in hand.legal_moves():
        options += [(letter, "r", total)
                    for total, letter in raise_totals(hand, raised).items()]
    for letter, move, total in options:
        after = deepcopy(hand)
        after.play(move, total)
        new_round = after.round != hand.round
        node.moves.append(letter)
        node.children.append(build_tree(after, name + letter + "/" * new_round,
                                        not new_round and (raised or move == "r")))
    return node


def walk(node):
    """This node and every node after it."""
    yield node
    for child in node.children:
        yield from walk(child)


if __name__ == "__main__":
    nodes = list(walk(build_tree()))
    for number, round_name in enumerate(ROUNDS):
        spots = [n for n in nodes if n.round == number and not n.finished]
        print(f"{round_name}: {len(spots)} situations, for example {spots[-1].name!r} "
              f"with moves {spots[-1].moves}")
    print(sum(n.finished for n in nodes), "ways the hand can end")
