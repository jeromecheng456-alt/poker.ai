from random import Random

from play_holdem import ask_move, play_hand

# 300 hands against an untrained (random) bot, with a player who also picks at random.
rng = Random(1)
showdowns = 0
for number in range(300):
    lines = []
    me = number % 2
    profit = play_hand({}, me, rng, lambda options: rng.choice(list(options)), lines.append)
    text = "\n".join(lines)
    assert -5000 <= profit <= 5000
    assert ("You win" in text) == (profit > 0) and ("You lose" in text) == (profit < 0)
    # The bot's cards are only shown at a showdown, in the second to last line.
    shown = [i for i, line in enumerate(lines) if "Bot has" in line]
    assert shown == ([] if "folds" in text or "You fold" in text else [len(lines) - 2])
    showdowns += bool(shown)
assert showdowns > 20

# Folding the small blind costs 50 cents.
assert play_hand({}, 0, rng, lambda options: "f", lambda line: None) == -50

# Wrong input is asked again, and capitals and spaces are fine.
answers = iter(["", "z", " H "])
assert ask_move({"f": "fold", "h": "raise to $2.00"}, lambda prompt: next(answers)) == "h"

print("All play tests pass.")
