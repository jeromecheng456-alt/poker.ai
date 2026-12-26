# Phase C3: trained Leduc bot against simple bots

## Goal

Test the CFR bot against a random bot and a simple rule-based bot, and build a bot that attacks the rule bot's weaknesses.

Changed during the work: the first goal was to beat both bots. The CFR bot only ties with the rule bot, because CFR learns not to lose rather than to win the most. The check was changed and the attack bot added.

## Approach

Work out the exact average: all 24 deals, every betting line, weighted by how likely each is. No random numbers, so every run gives the same result.

Rejected: playing 100,000 random hands (the result wobbles, and small edges need many hands).

## Design

New file `python/match_leduc.py`, tests in `python/test_match_leduc.py`. Every bot is a policy: spot -> move probabilities, the same format as C2.

- **Trained bot:** loaded from `web/src/leduc-policy.json`, the same bot as on the website.
- **Random bot:** the empty policy `{}`. C2 already plays unknown spots at random.
- **Rule bot:** never bluffs.

| Hand | No bet yet | Facing a bet |
|---|---|---|
| Round 1: K | raise | raise (call if raises are used up) |
| Round 1: Q | check | call |
| Round 1: J | check | fold |
| Round 2: pair | raise | raise (call if raises are used up) |
| Round 2: K, no pair | check | call |
| Round 2: J or Q, no pair | check | fold |

- **Attack bot:** the perfect opponent from C2 (`best_response`), which now also records its moves. It knows the rule bot's strategy exactly. Spots that never come up are played like the trained bot.
- **Match:** the first bot plays both seats, because player 1 is at a disadvantage. The result is its average chips per hand.

## Build order

1. Rule bot. Check: a valid move at all 288 spots, plus one example for each table cell.
2. Match function. Check: a bot against itself scores 0, and swapping the bots flips the sign.
3. Attack bot. Check: it wins exactly the exploitability that C2 works out for its target.
4. Results table, with each bot's worst case. Done when the trained bot scores above 0 against random and at least -0.01 against the rule bot.

## Risks (most to least)

1. Seat mix-up, so the score has the wrong sign. Guard: the swap check in step 2.
2. Reading the public card as a move, or the reverse. Guard: the example for each table cell.
3. Expecting too much. CFR learns to be hard to beat, not to win the most from weak players.

## Results

Chips per hand for the bot on the left:

| Bot | vs random | vs rule | vs trained | Worst case |
|---|---|---|---|---|
| trained | +0.724 | -0.003 | 0 | -0.010 |
| attack | +0.434 | +0.667 | -0.033 | -2.627 |
| rule | +0.828 | 0 | +0.003 | -0.667 |
| random | 0 | -0.828 | -0.724 | -2.374 |

## Not in C3

Hold'em, website changes.
