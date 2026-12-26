# Chance of winning in hold'em, found by dealing the unknown cards many times.
import random

from cards import DECK, score


def equity(mine, opponents=1, board=(), known=(), deals=10_000, rng=random):
    """Average share of the pot I win if everyone stays in to the end. A 2-way tie counts as half.

    mine and board are lists of cards. known holds opponent hands we can see;
    the other opponents get random cards.
    """
    unknown = opponents - len(known)
    assert len(mine) == 2 and len(board) <= 5 and unknown >= 0
    used = [*mine, *board, *(card for hand in known for card in hand)]
    assert len(set(used)) == len(used), "the same card appears twice"
    deck = [card for card in DECK if card not in used]
    to_come = 5 - len(board)

    total = 0
    for _ in range(deals):
        cards = rng.sample(deck, to_come + 2 * unknown)
        full_board = [*board, *cards[:to_come]]
        hands = [*known, *(cards[i:i + 2] for i in range(to_come, len(cards), 2))]
        my_score = score([*mine, *full_board])
        scores = [score([*hand, *full_board]) for hand in hands]
        if my_score >= max(scores):
            total += 1 / (1 + scores.count(my_score))  # split with anyone who ties
    return total / deals


if __name__ == "__main__":
    print("Two aces, everyone puts in $10 and stays to the end:")
    for opponents in range(1, 6):
        share = equity(["As", "Ah"], opponents)
        profit = share * 10 * (opponents + 1) - 10
        print(f"  {opponents} opponents: win {share:.0%}, average profit ${profit:.2f}")
