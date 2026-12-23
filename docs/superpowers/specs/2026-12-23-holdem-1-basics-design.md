# Hold'em step 1: basics for 2 to 6 players

## Goal

Correct no-limit hold'em rules, side pots, showdown and chance of winning. No bot yet.

## Setup

- 2 to 6 players, $50 buy-in, blinds $0.50 / $1 (50 big blinds). Stacks can differ.
- Money is whole cents (5000, 50, 100), to avoid rounding errors.

## Design (all in `python/`)

| File | Job | Check |
|---|---|---|
| `cards.py` | Deck, best hand from 5 to 7 cards | All 2,598,960 five-card hands give the known counts; 7-card scores match the best of all 21 five-card choices |
| `holdem.py` | Blinds, turn order, legal moves, 4 betting rounds, side pots, payout | Hand-worked examples; in thousands of random hands the total money never changes |
| `equity.py` | Chance of winning against 1 to 5 unknown hands | AA vs KK about 82%, AA vs one random hand about 85% |

## Rules

- No-limit: any bet up to the stack. Fixed bet sizes come in step 2.
- Smallest bet is $1. Smallest raise is the size of the last raise.
- An all-in smaller than that does not let players who already acted raise again.
- 2 players: the dealer posts the small blind and acts first before the flop, last after it.
- Split pot with odd cents: they go to the first winner left of the dealer.
- A bet nobody can match is returned to the bettor.

## Approach

Chance of winning: deal 10,000 random boards and opponent hands, then count (about plus or minus 1%).

Rejected: every possible deal (far too slow with 6 players); a ready-made library (less learning, but an option if step 2 training is too slow).

## Build order

1. Hand scoring.
2. Betting.
3. Side pots and payout.
4. Chance of winning.

## Risks (most to least)

1. Side pots when 3 or more players are all-in for different amounts. Guard: work one out by hand first, then use it as a test.
2. Turn order with 2 players, or when players have folded or are all-in. Guard: one example of each.
3. Speed: plain Python may be too slow for step 2 training. Measure it in step 2 before changing anything.

## Not in this step

CFR training, grouped hands, the advisor page, website changes, rake.
