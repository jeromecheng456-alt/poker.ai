# Cards and hand scoring for hold'em.
# A card is rank + suit, e.g. "As" = ace of spades, "Td" = ten of diamonds.
from collections import Counter

RANKS = "23456789TJQKA"  # weakest to strongest
SUITS = "cdhs"
DECK = [rank + suit for rank in RANKS for suit in SUITS]
VALUE = {rank: number for number, rank in enumerate(RANKS, start=2)}  # "2" -> 2, "A" -> 14

HAND_NAMES = ["high card", "pair", "two pair", "three of a kind", "straight",
              "flush", "full house", "four of a kind", "straight flush"]


def straight_high(values):
    """Top card of the best straight, or 0 if there is none."""
    values = set(values)
    if 14 in values:
        values.add(1)  # the ace also counts as 1, for A-2-3-4-5
    for high in range(14, 4, -1):
        if all(high - step in values for step in range(5)):
            return high
    return 0


def score(cards):
    """Score the best 5-card hand in 5 to 7 cards. A bigger score wins, equal is a tie.

    The first number is the hand type (its place in HAND_NAMES), the rest break ties.
    """
    values = sorted((VALUE[card[0]] for card in cards), reverse=True)
    suits = [card[1] for card in cards]

    flush = []  # values of the flush suit, if there is one
    for suit in SUITS:
        if suits.count(suit) >= 5:
            flush = sorted((VALUE[c[0]] for c in cards if c[1] == suit), reverse=True)
    if flush and straight_high(flush):
        return (8, straight_high(flush))

    # Biggest group first, then highest value: K K 7 7 A -> [(2, 13), (2, 7), (1, 14)]
    groups = sorted(((n, value) for value, n in Counter(values).items()), reverse=True)
    size1, first = groups[0]
    size2, second = groups[1]

    if size1 == 4:
        return (7, first, max(v for v in values if v != first))
    if size1 == 3 and size2 >= 2:
        return (6, first, second)
    if flush:
        return (5, *flush[:5])
    if straight_high(values):
        return (4, straight_high(values))
    if size1 == 3:
        return (3, first, *[v for v in values if v != first][:2])
    if size1 == 2 and size2 == 2:
        return (2, first, second, max(v for v in values if v not in (first, second)))
    if size1 == 2:
        return (1, first, *[v for v in values if v != first][:3])
    return (0, *values[:5])


if __name__ == "__main__":
    for text in ["As Ks 7d 7c Kh 2s 3d", "5h 4h 3h 2h Ah Kd Kc"]:
        result = score(text.split())
        print(text, "->", HAND_NAMES[result[0]], result)
