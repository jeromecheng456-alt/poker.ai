# Write the trained 6-player bot as one small file for the advisor page.
# First one byte of practice per spot, then one byte per move (chance x 255), then gzip.
import gzip
from pathlib import Path

from cards import VALUE
from train6 import STATE6_FILE, load_state, make_policy
from tree6 import FLOPS, build_tree, walk

BOT_FILE = Path(__file__).parent.parent / "web" / "public" / "bot6.bin"
ENOUGH = 100  # visits; below this the page says "little practice"

RANKS = sorted(VALUE, key=VALUE.get, reverse=True)
PREFLOP_GROUPS = [high + low + kind for i, high in enumerate(RANKS)
                  for low in RANKS[i:] for kind in ([""] if high == low else ["s", "o"])]
TENTHS = [str(tenth) for tenth in range(10)]
DRAWS = [tenth + "d" for tenth in TENTHS]


def groups_for(node):
    """All hand groups at this point. There are no draws left on the river."""
    if node.round == 0:
        return PREFLOP_GROUPS
    return TENTHS if node.round == 3 else TENTHS + DRAWS


def all_spots(root):
    """(spot name, number of moves) in the order of the file. The page uses the same order."""
    games = [root, *(FLOPS[key] for key in sorted(FLOPS))]
    for game in games:
        for node in walk(game):
            if not node.finished:
                for group in groups_for(node):
                    yield node.name + " " + group, len(node.moves)


def pack(order, policy, visits):
    practice, chances = bytearray(), bytearray()
    for name, moves in order:
        seen = visits.get(name, 0)
        practice.append(0 if seen == 0 else 1 if seen < ENOUGH else 2)
        chances += bytes(round(p * 255) for p in policy.get(name, [0] * moves))
    return bytes(practice + chances)


def unpack(order, data):
    """{spot name: (practice, chances)}, to check the file."""
    spots, at = {}, len(order)
    for i, (name, moves) in enumerate(order):
        spots[name] = data[i], [byte / 255 for byte in data[at:at + moves]]
        at += moves
    assert at == len(data)
    return spots


if __name__ == "__main__":
    done, trained = load_state(STATE6_FILE)
    policy = make_policy(trained)
    order = list(all_spots(build_tree()))
    missing = set(policy) - {name for name, _ in order}
    assert not missing, f"{len(missing)} trained spots have no place in the file"
    data = pack(order, policy, {name: spot.visits for name, spot in trained.items()})
    BOT_FILE.parent.mkdir(exist_ok=True)
    BOT_FILE.write_bytes(gzip.compress(data, 9, mtime=0))

    spots = unpack(order, gzip.decompress(BOT_FILE.read_bytes()))
    worst = max(abs(p - q) for name in policy for p, q in zip(policy[name], spots[name][1]))
    print(f"bot trained on {done:,} deals, {len(order):,} spots in the file")
    for level, words in enumerate(["never seen", f"under {ENOUGH} visits", "enough practice"]):
        print(f"  {words}: {sum(p == level for p in data[:len(order)]):,}")
    print(f"biggest rounding error: {worst:.2%}")
    print(f"size: {len(data) / 1e6:.1f} MB, compressed {BOT_FILE.stat().st_size / 1e6:.1f} MB")
