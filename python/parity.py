"""Write reference numbers that the TypeScript port must match."""
import json
from itertools import permutations
from pathlib import Path

from kuhn import CARDS
from train import play, totals

# All 6 deals in a fixed order, so there is no randomness to differ between languages.
for _ in range(1000):
    for cards in permutations(CARDS, 2):
        play(cards, "", [1, 1])

average = {spot: [t / sum(total) for t in total] for spot, total in totals.items()}
out = Path(__file__).parent.parent / "web" / "test" / "parity.json"
out.write_text(json.dumps(average, indent=2, sort_keys=True) + "\n")
print(f"wrote {len(average)} spots to {out}")
