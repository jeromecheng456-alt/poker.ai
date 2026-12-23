# Phase B: Kuhn poker web demo (design)

## Goal
A one-page site that shows CFR learning to bluff in the browser, then lets the visitor play against the result. No backend.

## Decisions
- Vite + plain TypeScript in `web/`. No UI framework, no chart library.
- Look: casino table (green felt, cards drawn with CSS, no image files).
- Deployed to Vercel as `ai-poker-with-bluffing`.

## Page, top to bottom
1. **Table (play).** You against the bot. Your card face up, bot's card face down until the hand ends. Two buttons (pass/fold, bet/call, labelled by situation). Running chip score. Who acts first alternates each hand.
2. **Training.** "Train" and "Reset" buttons. Deals run in batches so the page stays responsive. Shows deal count and bet % for each of the 12 spots.
3. **Bluff chart.** SVG lines over deals: opening bet rate with J, with K, and K divided by 3.
4. **Captions.** Two or three plain sentences beside each section.

## Files
| File | Job | Depends on |
|---|---|---|
| `web/src/kuhn.ts` | Cards, finished histories, payoff | nothing |
| `web/src/cfr.ts` | Regret matching, one training deal, average strategy | `kuhn.ts` |
| `web/src/game.ts` | State of one played hand, bot move | `kuhn.ts`, `cfr.ts` |
| `web/src/chart.ts` | Draw the SVG chart | nothing |
| `web/src/main.ts` | Connect buttons to the above | all |

## Behaviour
- The bot plays the **average** strategy, not the current one.
- The bot trains 100,000 deals when the page loads, so play works straight away. "Reset" clears it so the visitor can watch it learn from zero. An untrained bot plays 50/50.
- Buttons are disabled while it is not your turn.

## Matching the Python version
The two languages generate different random numbers from the same seed, so a shared seed cannot work. Instead:
- `python/parity.py` runs 1,000 iterations, each looping all 6 deals in a fixed order, using `play` from `train.py`. It writes the average strategy of all 12 spots to `web/test/parity.json`.
- A TypeScript test runs the same loop and compares each value to within 0.000001.

## Done checks
- Parity test passes.
- Payoff test covers all 5 endings.
- After training, J's opening bet rate is at most about 1/3 and K's is about 3 times J's. The exact value differs between runs, which is correct.
- `npm run build` passes; the page works on a phone screen.

## Build order
1. `kuhn.ts`, `cfr.ts`, parity test.
2. Training section.
3. Bluff chart.
4. Table (play).
5. Casino styling, captions, deploy.

Chunks of 20 to 40 lines, each explained in plain English.

## Not in scope
Leduc or hold'em, saving scores, accounts, sound, animation beyond simple CSS.
