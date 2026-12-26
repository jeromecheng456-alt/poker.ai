# Hold'em step 4: advisor page

## Goal

A phone page for a friendly home game where everyone knows and agrees. I type my cards, the board and each player's move; it suggests my move. The bot from step 3 is used as it is, with no more training.

## How it runs

- All in the browser, in TypeScript, on the existing site. New page `web/advisor.html`, not linked from the public demo.
- The strategy is one compressed file in `web/public/`, downloaded when the page opens.
- Rejected: a Python server on my laptop (has to be on at the table) and a hosted server (no backend, decided earlier).

## Using it

1. Choose number of players (2 to 6), my seat, my 2 cards.
2. For each player in turn: fold, call or check, or raise to an amount.
3. On my turn: the most likely move of the bot is shown big, with all its percentages below.
4. I enter what I really did. Board cards are added when each round starts. Undo takes back the last entry.

## When the real table does not match the bot

| Real table | What the page does |
|---|---|
| Stacks are not $50 | Never asks. One fixed line says "Assumes everyone has $50" |
| Fewer than 6 players | The missing seats, first to act first, count as folded before the hand starts. With 2 players the dealer is the small blind, so they take the bot's small blind and big blind seats; after the flop the bot then acts in the wrong order, so the page gives no bot move there |
| Odd bet size | Nearest size the bot knows. The page keeps the real pot, and suggested bets are worked out from it |
| 2 players on the flop | The bot's flop game with the nearest pot (it knows 18, from $2 to $18). If the real pot is over $27, no bot move |
| 3 or more players on the flop | No bot move: "The bot has no strategy here" |
| Re-raise the bot does not know | Counts as all-in if it is at least half of $50. Otherwise no bot move until a 2-player flop |
| Spot trained under 100 times | Bot move, marked "little practice" |
| Spot never seen in training | No bot move |

"No bot move" always shows the chance of winning and the price of calling (amount to call / pot after calling). The chance of winning is against random hands, so the page says it looks too high when someone bets big.

### Details settled in chunk 3

- "Nearest size" is by ratio: before the flop on the total raised to, after it on the share of the pot. A first raise to about $13 or more therefore counts as all-in.
- If a bet is 2 times or more away from the size used for it, the advice is marked as an odd bet size, because the real price is quite different from the one the bot learned.
- A raise on top of a bet the bot counted as all-in is treated as a call.
- If a big bet was counted as all-in but the real players still have money and play on, there is no bot move after it.
- After the flop, a re-raise the bot does not know means no bot move for the rest of the hand.
- All-in players enter their real amount, so a short all-in works. If nobody can answer a raise, the bot's raises count as calling.
- Suggested bets are rounded to $0.50.

## Strategy file

- Every spot in a fixed order: betting situations in the order `tree6.py` builds them, then the flop games by pot; within each, hand groups in a fixed order.
- One byte of practice per spot (0 never seen, 1 under 100 visits, 2 enough), then one byte per move (chance x 255).
- Compressed with gzip and unpacked by the page itself.

## Build order

| Chunk | What | Check |
|---|---|---|
| 1 | `python/export6.py`: write the strategy file | Reading it back gives the same chances to within 0.2 percentage points; size known |
| 2 | TypeScript port of cards, rules, betting lines, hand groups, chance of winning | Same answers as Python on many random spots |
| 3 | Advice logic: the table above | Tests for every row |
| 4 | Phone screen | Checked at phone width; load time measured |
| 5 | I try practice hands with a timer, then deploy | Entering a round is quick enough for a real table |

## Risks (most to least)

1. Typing five players' moves is too slow at a real table. Guard: time it in chunk 5 before any polish.
2. The TypeScript port drifts from Python. Guard: shared test values made by Python.
3. Following the advice where the bot is weak (calls too much before the flop, uneven stacks). Guard: the fixed notes on the page.

## Not in this step

Retraining, saving hand history, reading cards with a camera, asking for stack sizes.
