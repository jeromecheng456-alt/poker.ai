"""Write the trained Leduc bot, and reference payoffs, for the web demo.

Takes about 90 seconds. Rerun it whenever the rules or the training change.
"""
import json
from pathlib import Path

from leduc import is_finished, legal_moves, payoff, round_over
from train_leduc import all_deals, exploitability, train

WEB = Path(__file__).parent.parent / "web"


def all_endings(history=""):
    """Every way a hand can be bet from start to finish."""
    if is_finished(history):
        return [history]
    if round_over(history):
        history += "/"
    return [end for move in legal_moves(history) for end in all_endings(history + move)]


if __name__ == "__main__":
    payoffs = {
        history: {"".join(cards): payoff(*cards, history) for cards, _ in all_deals()}
        for history in all_endings()
    }
    (WEB / "test" / "leduc-payoffs.json").write_text(json.dumps(payoffs) + "\n")
    print("wrote payoffs for", len(payoffs), "endings")

    points = []
    for loops in [10, 30, 100, 300, 1000, 3000, 10_000]:
        policy = train(loops)
        points.append({"loops": loops, "exploitability": round(exploitability(policy), 4)})
        print(points[-1])

    # The bot on the page is the last, best-trained policy.
    rounded = {spot: [round(p, 4) for p in probabilities]
               for spot, probabilities in sorted(policy.items())}
    out = {"policy": rounded, "points": points}
    (WEB / "src" / "leduc-policy.json").write_text(json.dumps(out) + "\n")
    print("wrote", len(rounded), "spots")
