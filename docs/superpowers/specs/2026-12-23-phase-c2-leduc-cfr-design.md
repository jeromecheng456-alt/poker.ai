# Phase C2: CFR training on Leduc hold'em

## Goal

Teach the bot Leduc with CFR, in Python, using the rules in `python/leduc.py`.

## Approach

Visit every deal on every loop, weighted by how likely it is. No random numbers, so every run gives the same result.

Rejected: random deals (numbers wobble, slower to settle) and CFR+ (one more idea to learn; can be added later).

## Design

New file `python/train_leduc.py`. It reuses `leduc.py` for the rules and `get_strategy` from `regret.py`.

- **Deals:** (player 1 card, player 2 card, public card). 24 distinct deals with weights that add to 1.
- **Spot:** own card, public card (round 2 only), moves so far. 288 spots in total.
- **Values:** always player 1's chips. Flip the sign only when player 2 is choosing. The Kuhn trick of negating on every move fails here, because player 1 starts round 2 even after making the last move of round 1.

## Build order

1. Deal list. Check: 24 deals, weights add to 1.
2. CFR loop. Check: 288 spots, and player 1's average settles near -0.086 (the published Leduc value, quoted from memory).
3. Exploitability: what a perfect opponent could win from the bot. Check: falls towards 0. This does not depend on the published value.

## Risks (most to least)

1. Sign or turn-order bug in round 2. Guard: exploitability stalls above 0 if values are wrong.
2. Exploitability cheating by seeing the other player's card. Guard: the best response picks one move per spot, not per deal.
3. Slow training in pure Python. Guard: time 100 loops before choosing the total.

## Not in C2

Random and rule-based opponents (C3), hold'em, web demo changes.
