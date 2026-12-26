# Hold'em step 3: 6-player bot

## Goal

A bot that learns 6-player no-limit hold'em before the flop, and also plays the later rounds when exactly 2 players see the flop. It should be decent, not perfect.

## Setup

- 6 players, $50 each at the start of every hand, blinds $0.50 / $1. Money is whole cents.
- The rules in `holdem.py` stay as they are.

## Preflop

- Moves: fold, check or call, one full-pot raise, all-in.
- The pot is counted after calling, as in step 2: a raise goes to the current bet + pot + amount owed. The first player to raise goes to $3.50, or $4.50 if one player has already called.
- Only one full-pot raise per hand preflop, by any player. All-in is allowed whenever `holdem.py` allows a raise, also on top of that raise.
- The step 2 rules for the smallest legal raise and for 80% of all-in still apply.
- Spots: 6,068 betting situations x 169 starting hands = at most 1,025,492.

Why not 1/4 and half pot: the first raise would be to $2.00 or $2.25, so the bot would never learn a normal $3 to $4 raise.

## After the flop

- **2 players left:** normal betting on the flop, turn and river. Bet sizes (1/4 pot, half pot, all-in), hand groups and strong draws are the same as in step 2.
- **3 or more players left:** no more betting. All 5 board cards are dealt and `payout` pays the best hand.
- With equal stacks, 2 players who see the flop have paid the same amount. So flops with the same pot and the same money left share one strategy, whatever happened preflop. The first to act is the first player left of the dealer.
- The step 2 strategy file is not reused: it learned different pots and starting hands.

## Training

For each random deal, take the 6 players in turn:

1. At that player's turns, try every move and update their regrets.
2. At everyone else's turns, pick one random move from their current strategy.
3. The result is the average strategy, saved to a file.

Preflop and flop play train together.

The average has to weight each strategy by that player's own chance of getting there, not by what the other players happened to do. With 3 or more players the usual shortcut (adding up strategies at the visited spots) gets this wrong, so the code must correct for it.

Rejected: following every betting line, as in step 2. Too slow for a tree this size.

## Files (all in `python/`)

| Build order | File | Job | Check |
|---|---|---|---|
| 1 | `tree6.py` | Build all betting lines from `holdem.py` | 6,068 preflop situations; payouts match `holdem.py` |
| 2 | `deals6.py` | Prepare and save 6-player deals and hand groups | Groups follow the step 2 rules; time a small batch first |
| 3 | `train6.py` | Training loop, save the strategy | Same method gets the known Kuhn answer; average is right on a tiny 3-player example; AA folds under 0.5% preflop at spots trained 100+ times (changed on 2026-12-24 from "never folds": rare lines get too little practice) |
| 4 | `match6.py` | Play against simple bots | Done check below |
| 5 | `play6.py` | Play against the bot in the terminal | A few full hands played |

Preparing 100,000 deals should take roughly 3 times the 11 minutes of step 2. Time a short training run before any long one. Saved deals and strategies are not committed to git.

## Done check

Our bot plays against 5 copies of a simple bot, in every seat, on new random deals. The margin of error is shown (95%).

- Beats 5 random bots and 5 always-call bots: average minus margin is above 0.
- Loses no more than 5 cents a hand to 5 always-all-in bots and 5 rule bots: average minus margin is above -5 cents.

If the margin is too wide to decide, use more deals.

### Rule bot (agreed on 2026-12-24, before any results)

It never bluffs. When it would fold but checking is free, it checks.

| Situation | Move | Hands |
|---|---|---|
| Preflop, no raise yet | full-pot raise | 88+, AT+, KQ |
| Preflop, no raise yet | call or check | other pairs, two cards T or higher, suited aces, suited neighbours from 65s up |
| Preflop, facing a raise | all-in | QQ+, AK |
| Preflop, facing a raise | call | 77-JJ, AQ, AJs, KQs |
| Preflop, facing an all-in | call | QQ+, AK |
| After the flop | half pot, or call if it cannot | 70%+ chance of winning |
| After the flop | call | 50%+ or a strong draw |
| After the flop, facing an all-in | call | 80%+ |

## Risks (most to least)

1. With no betting after a 3-way flop, the bot will probably call too much preflop and undervalue acting last. The matches use the same shortcut, so they cannot show this. Guard: say so plainly; add that betting later as its own step.
2. With 3 or more players, CFR does not promise a strategy that cannot be beaten. Passing the done check only means "decent".
3. Training time is unknown until chunk 3. Rare spots may stay badly trained. Guard: count visits per spot and report the rarely visited ones.
4. Sharing one strategy between flops with the same pot ignores how the players got there. Guard: split them by preflop line if a match shows a clear weakness.

## Not in this step

Betting after the flop with 3 or more players, a second pot-size raise, uneven stacks, fewer than 6 players at the start, bets of other sizes (step 4), and the web page.
