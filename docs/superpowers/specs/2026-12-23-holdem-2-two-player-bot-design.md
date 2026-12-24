# Hold'em step 2: 2-player bot

## Goal

A bot that learns 2-player no-limit hold'em, preflop to river, with CFR. It should be decent, not perfect.

## Setup

- 2 players, $50 each at the start of every hand, blinds $0.50 / $1. Money is whole cents, as in step 1.
- The rules in `holdem.py` stay as they are ($1 minimum bet).

## Bet sizes

- 1/4 pot, half pot, all-in.
- The pot is counted after calling: a raise goes to the current bet + size x (pot + amount owed), rounded down to a cent.
- A size below the smallest legal raise becomes the smallest legal raise. Sizes that end up equal count as one.
- A size that reaches 80% or more of the all-in total becomes all-in.
- One 1/4 or half pot raise per round. The first bet after the flop counts as that raise; the blinds do not.
- All-in is allowed whenever `holdem.py` allows a raise, also on top of that one raise.
- This gives 944 betting situations: 8 preflop, 32 flop, 152 turn, 752 river.

## Hand groups

- Preflop: the 169 different starting hands (77, AKs, AKo, ...).
- Flop, turn, river: chance of winning against one random hand, in 10 equal groups (0-10%, 10-20%, ...). 100% goes in the top group.
- Flop and turn also get a yes/no for a strong draw.
- Strong draw: at least 8 unseen cards would each give a straight or flush that uses at least one of my own cards, and I do not have a straight or better already.
- At most 8 x 169 + (32 + 152) x 20 + 752 x 10 = 12,552 spots to learn.

A spot is the betting so far plus the group on the current round. The bot forgets its groups from earlier rounds.

## Training

Same CFR loop as Leduc, on random deals instead of every deal:

1. Deal both hands and all 5 board cards. Look up each player's group on each round.
2. Walk through every betting line, for both players.
3. Update regrets and strategy totals after each deal.
4. The result is the average strategy, saved to a file.

Rejected: following only some betting lines per deal. Faster, but noisier and new code to learn. It is the backup if training is too slow.

## Files (all in `python/`)

| Build order | File | Job | Check |
|---|---|---|---|
| 1 | `tree.py` | Build all betting lines once from `holdem.py` | 944 situations, split per round as above; payouts match `holdem.py` |
| 2 | `groups.py` | Cards to group; prepare and save many deals | Hand-picked examples: flush draw = yes, made flush = no, gutshot (4 cards) = no |
| 3 | `train_holdem.py` | CFR loop, save the strategy | AA never folds preflop; 72o folds far more than AA to an all-in |
| 4 | `match_holdem.py` | Play against 4 simple bots | Done check below |
| 5 | `play_holdem.py` | Play against the bot in the terminal | A few full hands played |

Saved deals and strategies are not committed to git.

## Done check

Each match uses new random deals (not the training deals), both seats, and the exact average over all betting lines per deal. The margin of error is shown (95%).

- Beats a random bot and an always-call bot: average minus margin is above 0.
- Loses no more than 5 cents a hand to an always-all-in bot and a simple rule bot: average minus margin is above -5 cents.

If the margin is too wide to decide, use more deals. The rule bot is agreed before chunk 4, before seeing any results.

## Risks (most to least)

1. No exact "how beatable is it" score, unlike Leduc. Passing the done check does not make it GTO. Guard: four different opponents, and say so plainly.
2. Grouping loses detail: different hands in one group are played the same way. Guard: more groups if a match shows a clear weakness.
3. Training speed is not measured yet. Guard: time 100 deals in chunk 3 before any long run.
4. Preparing groups takes about 22 ms per deal (measured 3.6 ms per chance of winning with 200 random deals). Guard: do it once and save it, on several cores if needed.

## Not in this step

3 or more players, uneven stacks, bets of other sizes (step 4), the web page, and the house rule that every re-raise is at least double (it cannot matter with one sized raise per round).
