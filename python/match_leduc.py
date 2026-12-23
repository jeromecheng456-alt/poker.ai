# Leduc matches: the trained bot against simpler bots.
# Every bot is a "policy", as in train_leduc.py: spot -> move probabilities.

import json
from pathlib import Path

from leduc import DECK, legal_moves
from train_leduc import (all_deals, best_response, expected_value, exploitability,
                         whose_turn)

POLICY_FILE = Path(__file__).parent.parent / "web" / "src" / "leduc-policy.json"


def load_trained_bot():
    """The CFR bot, exactly as used on the website."""
    return json.loads(POLICY_FILE.read_text())["policy"]


def split_spot(spot):
    """"KJcrc/r" -> ("K", "J", "crc/r"). Round 1 has no public card yet."""
    if "/" in spot:
        return spot[0], spot[1], spot[2:]
    return spot[0], "", spot[1:]


def rule_move(spot):
    """The rule bot's move: raise strong hands, call medium, fold weak. No bluffs."""
    card, public, history = split_spot(spot)
    moves = legal_moves(history)
    strong = card == public if public else card == "K"
    medium = card == "K" if public else card == "Q"
    if strong:
        return "r" if "r" in moves else "c"  # call once the raises are used up
    if medium or "f" not in moves:  # nothing to fold to, so check
        return "c"
    return "f"


def always(spot, chosen):
    """Probabilities for a bot that always makes the chosen move at this spot."""
    return [1 if move == chosen else 0 for move in legal_moves(split_spot(spot)[2])]


def rule_bot(spots):
    """The rule bot as a policy."""
    return {spot: always(spot, rule_move(spot)) for spot in spots}


def attack_bot(target, backup):
    """The bot that wins the most from `target`, whose strategy it knows exactly.

    Spots that never come up against `target` are played like `backup`.
    """
    choices = {}
    for me in (0, 1):
        for card in set(DECK):
            mine = [(cards, chance) for cards, chance in all_deals() if cards[me] == card]
            best_response(target, me, mine, "", choices)
    return backup | {spot: always(spot, move) for spot, move in choices.items()}


def seat(spot):
    """Who acts at this spot: 0 = player 1, 1 = player 2."""
    return whose_turn(split_spot(spot)[2])


def play_seats(player1, player2):
    """Player 1's average chips per hand, over every deal."""
    # Each spot belongs to one seat, so two bots fit into a single policy.
    table = {spot: p for spot, p in player1.items() if seat(spot) == 0}
    table.update({spot: p for spot, p in player2.items() if seat(spot) == 1})
    return sum(chance * expected_value(table, cards) for cards, chance in all_deals())


def match(bot, opponent):
    """Chips per hand `bot` wins, averaged over sitting in both seats."""
    return (play_seats(bot, opponent) - play_seats(opponent, bot)) / 2


if __name__ == "__main__":
    trained = load_trained_bot()
    rules = rule_bot(trained)
    bots = {"trained": trained, "attack": attack_bot(rules, trained),
            "rule": rules, "random": {}}
    print("Chips per hand. The attack bot is built to beat the rule bot.")
    print("Worst case = result against a perfect opponent.\n")
    print(f"{'':8}  vs random  vs rule  vs trained  worst case")
    for name, bot in bots.items():
        print(f"{name:8} {match(bot, {}):+10.3f} {match(bot, rules):+8.3f} "
              f"{match(bot, trained):+11.3f} {-exploitability(bot):+11.3f}")
