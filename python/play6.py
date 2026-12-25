# Play 6-player hold'em against five copies of the trained bot in the terminal.
import json
from random import Random

from cards import DECK, HAND_NAMES, score
from groups import group
from holdem import BUY_IN, ROUNDS, Hand
from match6 import trained
from play_holdem import CARDS_OUT, ask_move, money, move_options
from train6 import POLICY6_FILE
from tree6 import build_tree, pot_raise

# Seat 0 is always the dealer. My own seat changes every hand instead.
POSITIONS = ["dealer", "small blind", "big blind", "first to act", "second to act",
             "third to act"]


def signed(cents):
    return ("+" if cents >= 0 else "-") + money(abs(cents))


def play_hand(bot, root, me, rng, ask=ask_move, show=print):
    """One hand. me is my seat, 0 = dealer. Returns my profit in cents."""
    cards = rng.sample(DECK, 17)
    hands, board = [cards[2 * p:2 * p + 2] for p in range(6)], cards[12:]
    hand, node, pair = Hand([BUY_IN] * 6), root, None
    # Bot 1 sits on my left, Bot 5 on my right.
    names = ["You" if p == me else f"Bot {(p - me) % 6} ({POSITIONS[p]})" for p in range(6)]
    show(f"\nYour cards: {' '.join(hands[me])}   You are: {POSITIONS[me]}")

    round_shown = 0
    while True:
        if node.finished and pair is None and node.flop:
            node, pair = node.flop, node.pair  # on to the 2-player flop game
        if node.finished:
            break
        if node.round > round_shown:
            round_shown = node.round
            show(f"{ROUNDS[round_shown].capitalize()}: "
                 f"{' '.join(board[:CARDS_OUT[round_shown]])}   pot {money(sum(hand.paid))}")
        player = pair[node.player] if pair else node.player
        assert player == hand.turn  # the tree and the real hand must agree
        raises = None
        if pair is None:
            raises = pot_raise(hand, "p" in node.name) if "a" in node.moves else {}
        options = move_options(node, hand, raises)
        if player == me:
            letter = ask({key: words for key, (words, _) in options.items()})
        else:
            # A bot only looks at its own cards and the board so far.
            own_group = group(hands[player], board[:CARDS_OUT[node.round]], rng)
            letter = rng.choices(node.moves, bot(node, own_group))[0]
        words, total = options[letter]
        first, _, rest = words.partition(" ")
        show(f"  {names[player]} {first}{'s' * (player != me)} {rest}".rstrip())
        hand.play(letter if letter in "fc" else "r", total)
        node = node.children[node.moves.index(letter)]

    alive = [p for p in range(6) if not hand.folded[p]]
    scores = [score(cards + board) for cards in hands]
    won = hand.payout(scores)
    if len(alive) > 1:
        if not hand.finished:
            show(f"{len(alive)} players see the flop: no more betting, the best hand wins.")
        show(f"Board: {' '.join(board)}   pot {money(sum(hand.paid))}")
        for p in alive:
            show(f"  {names[p]}: {' '.join(hands[p])}, {HAND_NAMES[scores[p][0]]}"
                 + f", gets {money(won[p])}" * (won[p] > 0))
    else:
        show(f"Everyone else folded. {names[alive[0]]} {'win' if alive[0] == me else 'wins'} "
             f"the pot.")
    profit = won[me] - hand.paid[me]
    show(f"Your result: {signed(profit)}")
    return profit


if __name__ == "__main__":
    print("Loading the bot...")
    bot, root = trained(json.loads(POLICY6_FILE.read_text())), build_tree()
    print("6-player hold'em, $0.50/$1 blinds. Everyone starts every hand with $50.")
    print("Cards: s = spades, h = hearts, d = diamonds, c = clubs, T = ten.")
    rng, total, count = Random(), 0, 0
    try:
        while True:
            # The dealer button moves one seat to the left each hand.
            total += play_hand(bot, root, -count % 6, rng)
            count += 1
            print(f"After {count} hands: {signed(total)}")
    except (EOFError, KeyboardInterrupt):
        print(f"\nStopped after {count} hands: {signed(total)}")
