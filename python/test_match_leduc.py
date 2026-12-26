from leduc import legal_moves
from match_leduc import (attack_bot, load_trained_bot, match, rule_bot, rule_move,
                         seat, split_spot)
from train_leduc import exploitability

trained = load_trained_bot()
assert len(trained) == 288

assert split_spot("Kcr") == ("K", "", "cr")
assert split_spot("KJcrc/r") == ("K", "J", "crc/r")

# One example for each cell of the table in the spec, plus "raises used up".
examples = {
    "K": "r", "Kr": "r", "Krr": "c",
    "Q": "c", "Qr": "c",
    "J": "c", "Jr": "f",
    "QQcc/": "r", "QQcc/r": "r", "QQcc/rr": "c",
    "KJcc/": "c", "KJcc/r": "c",
    "QJcc/": "c", "QJcc/r": "f", "JKcc/r": "f",
}
for spot, move in examples.items():
    assert rule_move(spot) == move, spot

rules = rule_bot(trained)
assert rules.keys() == trained.keys()
for spot, probabilities in rules.items():
    assert len(probabilities) == len(legal_moves(split_spot(spot)[2])), spot
    assert sorted(probabilities)[-1] == 1 and sum(probabilities) == 1, spot

# Player 1 starts both rounds.
assert seat("K") == 0 and seat("Kr") == 1 and seat("KJcrc/") == 0

# By hand: a bot that always folds to a bet loses its ante (1 chip) every hand
# to a bot that always raises, whichever seat it is in.
raiser, folder = {}, {}
for spot in trained:
    moves = legal_moves(split_spot(spot)[2])
    raiser[spot] = [1 if m == ("r" if "r" in moves else "c") else 0 for m in moves]
    folder[spot] = [1 if m == moves[0] else 0 for m in moves]  # fold, or check
assert abs(match(raiser, folder) - 1) < 1e-9

bots = [trained, rules, {}]
for bot in bots:
    assert abs(match(bot, bot)) < 1e-9
    for other in bots:  # swapping the bots flips the sign
        assert abs(match(bot, other) + match(other, bot)) < 1e-9

# The goal of phase C3. CFR promises not to lose, rather than to win the most:
# the trained bot beats random and roughly ties with the rule bot.
assert match(trained, {}) > 0
assert match(trained, rules) >= -0.01

# The attack bot wins exactly what C2 says a perfect opponent can win.
for target in [rules, {}]:
    attacker = attack_bot(target, trained)
    assert attacker.keys() == trained.keys()
    assert abs(match(attacker, target) - exploitability(target)) < 1e-9

print("all tests pass")
