import random

from kuhn import CARDS, FINISHED, payoff
from regret import get_strategy

regrets = {}  # spot -> running regret for [pass, bet]
totals = {}   # spot -> running sum of strategies, used for the average


def play(cards, history, reach):
    """Play out every move from here. Returns chips for the player whose turn it is."""
    player = len(history) % 2  # 0 = player 1, 1 = player 2
    if history in FINISHED:
        result = payoff(cards[0], cards[1], history)
        return result if player == 0 else -result

    spot = cards[player] + history  # all this player knows: own card + moves so far
    regret = regrets.setdefault(spot, [0, 0])
    total = totals.setdefault(spot, [0, 0])
    strategy = get_strategy(regret)

    values = []
    for i, move in enumerate("pb"):
        next_reach = reach.copy()
        next_reach[player] *= strategy[i]
        # minus: what the opponent wins, I lose
        values.append(-play(cards, history + move, next_reach))

    average = sum(s * v for s, v in zip(strategy, values))
    for i in range(2):
        regret[i] += reach[1 - player] * (values[i] - average)
        total[i] += reach[player] * strategy[i]
    return average


if __name__ == "__main__":
    random.seed(1)
    rounds = 100_000
    winnings = 0
    for _ in range(rounds):
        cards = random.sample(CARDS, 2)
        winnings += play(cards, "", [1, 1])

    for spot in sorted(totals, key=lambda s: (len(s), CARDS.index(s[0]), s)):
        passed, bet = totals[spot]
        print(f"{spot:4} bets {bet / (passed + bet):.2f}")
    print(f"player 1 average: {winnings / rounds:.3f}")
