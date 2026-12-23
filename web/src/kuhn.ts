export const CARDS = ["J", "Q", "K"] as const; // weakest to strongest
export type Card = (typeof CARDS)[number];

// A game is written as a string of moves: "p" = pass or fold, "b" = bet or call.
export const FINISHED = ["pp", "bb", "bp", "pbb", "pbp"];

// Showdown: the higher card wins. Returns 1 or 2.
export function winner(card1: Card, card2: Card): 1 | 2 {
  return CARDS.indexOf(card1) > CARDS.indexOf(card2) ? 1 : 2;
}

// Chips player 1 wins (negative = loses) when the game is finished.
export function payoff(card1: Card, card2: Card, history: string): number {
  if (history === "bp") return 1; // player 2 folded
  if (history === "pbp") return -1; // player 1 folded
  const stake = history.includes("b") ? 2 : 1; // ante, plus 1 if a bet was called
  return winner(card1, card2) === 1 ? stake : -stake;
}
