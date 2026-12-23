MOVES = ["fold", "call"]


def get_strategy(regrets):
    """Turn regrets into how often to play each move."""
    positive = [max(r, 0) for r in regrets]  # negative regret counts as 0
    total = sum(positive)
    if total == 0:                           # no preference yet: split evenly
        return [1 / len(regrets)] * len(regrets)
    return [p / total for p in positive]


if __name__ == "__main__":
    payoffs = [-1, 2]  # you hold K, they hold Q and bet
    regrets = [0, 0]   # running total for fold, call

    for round_number in range(1, 4):
        strategy = get_strategy(regrets)
        average = sum(s * p for s, p in zip(strategy, payoffs))
        for i in range(len(MOVES)):
            regrets[i] += payoffs[i] - average
        print("Round", round_number, "played", strategy, "average", average, "regrets", regrets)
