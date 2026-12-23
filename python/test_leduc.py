from leduc import (chips_in, is_finished, legal_moves, payoff,
                   round_over, winner)

# Nothing to call: no fold.
assert legal_moves("") == ["c", "r"]
assert legal_moves("c") == ["c", "r"]
# Facing a bet.
assert legal_moves("r") == ["f", "c", "r"]
# Facing the second raise: no third raise.
assert legal_moves("rr") == ["f", "c"]
assert legal_moves("crr") == ["f", "c"]
# Round 2 starts fresh.
assert legal_moves("rrc/") == ["c", "r"]
assert legal_moves("rrc/r") == ["f", "c", "r"]

# Round over.
for history in ["cc", "rc", "crc", "rrc", "crrc", "rc/cc"]:
    assert round_over(history), history
for history in ["", "c", "r", "cr", "rr", "rc/", "rc/c"]:
    assert not round_over(history), history
# Hand over: a fold, or the end of round 2.
for history in ["rf", "crrf", "cc/rf", "cc/cc", "crc/rrc"]:
    assert is_finished(history), history
for history in ["", "cc", "crc", "cc/", "cc/c", "crc/rr"]:
    assert not is_finished(history), history

# Chips put in by each player.
assert chips_in("") == [1, 1]
assert chips_in("cc") == [1, 1]
assert chips_in("rf") == [3, 1]        # P2 folds to a bet
assert chips_in("crf") == [1, 3]       # P1 folds to a bet
assert chips_in("rrc") == [5, 5]
assert chips_in("rc/rf") == [7, 3]
assert chips_in("crc/rrc") == [11, 11]
assert chips_in("rrc/rrc") == [13, 13]  # biggest possible pot

# Showdown.
assert winner("J", "K", "J") == 1   # pair beats higher card
assert winner("K", "Q", "Q") == 2
assert winner("K", "J", "Q") == 1   # no pair: higher card
assert winner("J", "Q", "K") == 2
assert winner("Q", "Q", "K") == 0   # split
# Payoff for player 1.
assert payoff("J", "K", "Q", "rc/rf") == 3     # P2 folds, even holding the better card
assert payoff("K", "J", "Q", "crf") == -1      # P1 folds
assert payoff("J", "K", "J", "crc/rrc") == 11
assert payoff("J", "K", "Q", "crc/rrc") == -11
assert payoff("Q", "Q", "K", "rrc/rrc") == 0


# Play every possible hand to the end and check the rules agree with each other.
def all_hands(history=""):
    if is_finished(history):
        return [history]
    if round_over(history):
        history += "/"
    return [h for move in legal_moves(history) for h in all_hands(history + move)]


hands = all_hands()
assert len(hands) == len(set(hands)) == 49
for history in hands:
    if not history.endswith("f"):   # showdown: both must have put in the same
        first, second = chips_in(history)
        assert first == second, history

print("all tests pass")
