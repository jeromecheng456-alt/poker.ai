# CFR for Leduc hold'em. Every deal is visited on every loop, so no luck is involved.
# All values are player 1's chips. A "policy" maps a spot to move probabilities.

from collections import Counter
from itertools import permutations

from leduc import DECK, is_finished, legal_moves, payoff, round_over
from regret import get_strategy


def all_deals():
    """Every (player 1 card, player 2 card, public card) and how likely it is."""
    counts = Counter(permutations(DECK, 3))  # all ways to draw 3 of the 6 cards
    total = sum(counts.values())
    return [(cards, count / total) for cards, count in counts.items()]


def whose_turn(history):
    return len(history.split("/")[-1]) % 2  # player 1 starts both rounds


def spot_name(cards, history):
    """All the player to move knows: own card, public card (round 2), moves."""
    public = cards[2] if "/" in history else ""
    return cards[whose_turn(history)] + public + history


def play(cards, history, reach, chance, regrets, totals, changes):
    """One CFR pass over a single deal. Returns player 1's expected chips."""
    if is_finished(history):
        return payoff(*cards, history)
    if round_over(history):
        history += "/"

    player = whose_turn(history)
    spot = spot_name(cards, history)
    moves = legal_moves(history)
    strategy = get_strategy(regrets.setdefault(spot, [0] * len(moves)))

    values = []
    for move, probability in zip(moves, strategy):
        next_reach = reach.copy()
        next_reach[player] *= probability
        values.append(play(cards, history + move, next_reach, chance,
                           regrets, totals, changes))
    average = sum(p * v for p, v in zip(strategy, values))

    sign = 1 if player == 0 else -1  # player 2 wants player 1's chips to be low
    change = changes.setdefault(spot, [0] * len(moves))
    total = totals.setdefault(spot, [0] * len(moves))
    for i in range(len(moves)):
        change[i] += chance * reach[1 - player] * sign * (values[i] - average)
        total[i] += chance * reach[player] * strategy[i]
    return average


def train(loops):
    """Run CFR and return the average policy (the one that gets close to perfect)."""
    regrets, totals = {}, {}
    deals = all_deals()
    for _ in range(loops):
        changes = {}
        for cards, chance in deals:
            play(cards, "", [1, 1], chance, regrets, totals, changes)
        # Apply only after all deals, so the order of deals does not matter.
        for spot, change in changes.items():
            regrets[spot] = [r + c for r, c in zip(regrets[spot], change)]
    # get_strategy also normalises: it turns running totals into probabilities.
    return {spot: get_strategy(total) for spot, total in totals.items()}


def probabilities(policy, cards, history):
    """The policy at this spot. A spot it has never seen is played at random."""
    moves = legal_moves(history)
    return policy.get(spot_name(cards, history), [1 / len(moves)] * len(moves))


def expected_value(policy, cards, history=""):
    """Player 1's expected chips on one deal when both follow the policy."""
    if is_finished(history):
        return payoff(*cards, history)
    if round_over(history):
        history += "/"
    return sum(p * expected_value(policy, cards, history + move)
               for move, p in zip(legal_moves(history),
                                  probabilities(policy, cards, history)))


def best_response(policy, me, deals, history, choices=None):
    """Most chips player `me` can win against the policy.

    `deals` holds every deal `me` cannot tell apart, each weighted by how likely
    it is that chance and the opponent lead here. One move is chosen for the
    whole group, so `me` never peeks at the opponent's card. Pass a dict as
    `choices` to also record the chosen move at each spot that can come up.
    """
    if is_finished(history):
        sign = 1 if me == 0 else -1
        return sum(weight * sign * payoff(*cards, history) for cards, weight in deals)
    if round_over(history):  # the public card appears: split the group by it
        groups = {}
        for cards, weight in deals:
            groups.setdefault(cards[2], []).append((cards, weight))
        return sum(best_response(policy, me, group, history + "/", choices)
                   for group in groups.values())

    moves = legal_moves(history)
    if whose_turn(history) == me:
        values = [best_response(policy, me, deals, history + move, choices)
                  for move in moves]
        best = max(values)
        if choices is not None and sum(weight for _, weight in deals) > 0:
            choices[spot_name(deals[0][0], history)] = moves[values.index(best)]
        return best
    total = 0
    for i, move in enumerate(moves):
        reached = [(cards, weight * probabilities(policy, cards, history)[i])
                   for cards, weight in deals]
        total += best_response(policy, me, reached, history + move, choices)
    return total


def exploitability(policy):
    """Chips per hand a perfect opponent wins from the policy. 0 = unbeatable."""
    total = 0
    for me in (0, 1):
        for card in set(DECK):
            mine = [(cards, chance) for cards, chance in all_deals() if cards[me] == card]
            total += best_response(policy, me, mine, "")
    return total / 2  # average over sitting as player 1 and player 2


if __name__ == "__main__":
    loops = 0
    for target in [10, 100, 1000, 10_000]:  # the last one takes about a minute
        policy = train(target)
        value = sum(chance * expected_value(policy, cards)
                    for cards, chance in all_deals())
        print(f"{target:5} loops: player 1 gets {value:+.4f} chips, "
              f"exploitability {exploitability(policy):.4f}")

    print("\nRound 1 opening move (check / raise):")
    for card in ["J", "Q", "K"]:
        check, bet = policy[card]
        print(f"  {card}: {check:.2f} / {bet:.2f}")
    print(len(policy), "spots learned")
