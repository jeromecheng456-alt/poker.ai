import random

CARDS = ["J", "Q", "K"]  # weakest to strongest

# A game is written as a string of moves: "p" = pass or fold, "b" = bet or call.
FINISHED = ["pp", "bb", "bp", "pbb", "pbp"]


def winner(card1, card2):
    """Showdown: the higher card wins. Returns 1 or 2."""
    return 1 if CARDS.index(card1) > CARDS.index(card2) else 2


def payoff(card1, card2, history):
    """Chips player 1 wins (negative = loses) when the game is finished."""
    if history == "bp":   # player 2 folded
        return 1
    if history == "pbp":  # player 1 folded
        return -1
    stake = 2 if "b" in history else 1  # ante, plus 1 if a bet was called
    return stake if winner(card1, card2) == 1 else -stake


if __name__ == "__main__":
    card1, card2 = random.sample(CARDS, 2)  # deal two different cards
    print("Player 1:", card1, " Player 2:", card2)
    for history in FINISHED:
        print(history, "-> player 1 gets", payoff(card1, card2, history))
