# Leduc hold'em rules.
# Moves: "f" = fold, "c" = check or call, "r" = bet or raise.
# "/" separates the two betting rounds, e.g. "crc/rrc".

RANKS = ["J", "Q", "K"]  # weakest to strongest
DECK = RANKS * 2         # two of each
MAX_RAISES = 2  # per round
ANTE = 1
RAISE_SIZES = [2, 4]  # round 1, round 2


def legal_moves(history):
    """Moves the next player can make. Only valid while the hand is still going."""
    this_round = history.split("/")[-1]  # only the current round matters
    moves = ["c"]
    if this_round.endswith("r"):  # facing a bet, so folding makes sense
        moves = ["f", "c"]
    if this_round.count("r") < MAX_RAISES:
        moves.append("r")
    return moves


def round_over(history):
    """A round ends on a call or second check: last move "c", at least 2 moves."""
    this_round = history.split("/")[-1]
    return len(this_round) >= 2 and this_round.endswith("c")


def is_finished(history):
    """The hand ends on a fold, or when round 2 is over."""
    if history.endswith("f"):
        return True
    return "/" in history and round_over(history)


def chips_in(history):
    """Total chips [player 1, player 2] have put in."""
    chips = [ANTE, ANTE]
    for round_number, moves in enumerate(history.split("/")):
        for turn, move in enumerate(moves):
            player = turn % 2  # player 1 starts both rounds
            other = 1 - player
            if move == "c":    # match the other player
                chips[player] = chips[other]
            elif move == "r":  # match, then add the raise
                chips[player] = chips[other] + RAISE_SIZES[round_number]
    return chips


def winner(card1, card2, public):
    """Showdown. Returns 1 or 2, or 0 for a split pot."""
    if card1 == card2:
        return 0
    if card1 == public:  # a pair beats any single card
        return 1
    if card2 == public:
        return 2
    return 1 if RANKS.index(card1) > RANKS.index(card2) else 2


def payoff(card1, card2, public, history):
    """Chips player 1 wins (negative = loses) when the hand is finished."""
    chips = chips_in(history)
    if history.endswith("f"):
        last_round = history.split("/")[-1]
        folder = (len(last_round) - 1) % 2  # 0 = player 1, 1 = player 2
        result = 2 if folder == 0 else 1
    else:
        result = winner(card1, card2, public)
    if result == 1:
        return chips[1]   # player 1 gains what player 2 put in
    if result == 2:
        return -chips[0]  # player 1 loses what they put in
    return 0


if __name__ == "__main__":
    for history in ["", "c", "r", "cr", "rr", "crc/", "crc/r"]:
        print(repr(history), "->", legal_moves(history))
