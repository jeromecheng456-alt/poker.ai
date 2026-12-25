# Play 2-player hold'em against the trained bot in the terminal.
import json
from random import Random

from cards import DECK, HAND_NAMES, score
from groups import group
from holdem import BUY_IN, ROUNDS, Hand
from train_holdem import POLICY_FILE, TREE, probabilities
from tree import raise_totals

CARDS_OUT = [0, 3, 4, 5]  # board cards on the table in each round


def money(cents):
    return f"${cents / 100:.2f}"


def move_options(node, hand, raises=None):
    """The moves allowed here, as {letter: (words, total to raise to)}.

    raises is {total: letter}. Without it, the 2-player bet sizes are used.
    """
    owed = hand.to_call(hand.turn)
    if raises is None:
        raised = any(letter in node.name.split("/")[-1] for letter in "qh")
        raises = raise_totals(hand, raised) if "a" in node.moves else {}
    totals = {letter: total for total, letter in raises.items()}
    words = {"f": "fold", "c": f"call {money(owed)}" if owed else "check"}
    verb = "raise to" if hand.high else "bet"
    for letter, total in totals.items():
        words[letter] = f"{verb} {money(total)}" + " (all-in)" * (letter == "a")
    return {letter: (words[letter], totals.get(letter)) for letter in node.moves}


def ask_move(options, read=input):
    """Ask until the answer is one of the letters. "x" stops the game."""
    menu = ", ".join(f"{letter} = {words}" for letter, words in options.items())
    while True:
        answer = read(f"  Your move ({menu}, x = stop): ").strip().lower()
        if answer in options:
            return answer
        if answer == "x":
            raise EOFError


def play_hand(policy, me, rng, ask=ask_move, show=print):
    """One hand. me is my seat, 0 = dealer. Returns my profit in cents."""
    cards = rng.sample(DECK, 9)
    hands, board = [cards[:2], cards[2:4]], cards[4:]
    hand, node = Hand([BUY_IN, BUY_IN]), TREE
    show(f"\nYour cards: {' '.join(hands[me])}   "
         f"({'you are' if me == 0 else 'the bot is'} the dealer)")
    round_shown = 0
    while not node.finished:
        if node.round > round_shown:
            round_shown = node.round
            show(f"{ROUNDS[round_shown].capitalize()}: "
                 f"{' '.join(board[:CARDS_OUT[round_shown]])}   pot {money(sum(hand.paid))}")
        options = move_options(node, hand)
        player = node.player
        if player == me:
            letter = ask({key: words for key, (words, _) in options.items()})
        else:
            # The bot only looks at its own cards and the board so far.
            seen = board[:CARDS_OUT[node.round]]
            groups = {node.round: group(hands[player], seen, rng)}
            letter = rng.choices(node.moves, probabilities(policy, node, groups))[0]
        words, total = options[letter]
        first, _, rest = words.partition(" ")
        show(f"  {'You' if player == me else 'Bot'} {first}{'s' * (player != me)} {rest}".rstrip())
        hand.play({"f": "f", "c": "c"}.get(letter, "r"), total)
        node = node.children[node.moves.index(letter)]

    scores = [score(cards + board) for cards in hands]
    if not any(hand.folded):
        show(f"Board: {' '.join(board)}")
        show(f"You have {HAND_NAMES[scores[me][0]]}. Bot has {' '.join(hands[1 - me])}, "
             f"{HAND_NAMES[scores[1 - me][0]]}.")
    profit = hand.payout(scores)[me] - hand.paid[me]
    show(f"You win {money(profit)}" if profit > 0 else
         f"You lose {money(-profit)}" if profit < 0 else "Split pot")
    return profit


if __name__ == "__main__":
    policy = json.loads(POLICY_FILE.read_text())
    print("2-player hold'em, $0.50/$1 blinds. Both start every hand with $50.")
    print("Cards: s = spades, h = hearts, d = diamonds, c = clubs, T = ten.")
    rng, total, count = Random(), 0, 0
    try:
        while True:
            total += play_hand(policy, count % 2, rng)
            count += 1
            print(f"After {count} hands: {'+' if total >= 0 else '-'}{money(abs(total))}")
    except (EOFError, KeyboardInterrupt):
        print(f"\nStopped after {count} hands: {'+' if total >= 0 else '-'}{money(abs(total))}")
