from random import Random

from cards import DECK, score
from deals6 import make_batch, make_deal, ranks
from groups import BATCH, group

# Bigger rank wins, equal scores get the same rank.
assert ranks([(1, 5), (0, 9), (3, 2), (1, 5)]) == [1, 0, 2, 1]


def check(seed):
    """Deal the same cards here and compare with what make_deal says."""
    *groups, places = make_deal(Random(seed))
    cards = Random(seed).sample(DECK, 17)
    hands = [cards[2 * p:2 * p + 2] for p in range(6)]
    board = cards[12:]
    assert len(groups) == len(places) == 6
    for hand, mine in zip(hands, groups):
        assert len(mine) == 4 and mine[0] == group(hand)
        for name in mine[1:]:
            assert 0 <= int(name[0]) <= 9 and name[1:] in ("", "d")
        assert "d" not in mine[3]  # no draws left on the river
    scores = [score(hand + board) for hand in hands]
    for a in range(6):
        for b in range(6):
            assert (places[a] > places[b]) == (scores[a] > scores[b])


if __name__ == "__main__":  # needed because prepare() starts extra processes
    for seed in range(200):
        check(seed)

    # The same name always gives the same deals, and different batches differ.
    batch = make_batch("a")
    assert len(batch) == BATCH
    assert batch == make_batch("a") and batch != make_batch("b")

    # Every seat should be dealt pairs equally often: 3 in 51, about 5.9%.
    rng = Random(2)
    pairs = [0] * 6
    for _ in range(20_000):
        cards = rng.sample(DECK, 17)
        for p in range(6):
            pairs[p] += len(group(cards[2 * p:2 * p + 2])) == 2
    assert all(0.052 < count / 20_000 < 0.066 for count in pairs)
    print("All 6-player deal tests pass.")
