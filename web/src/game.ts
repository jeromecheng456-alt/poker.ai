import { betRate, type Table } from "./cfr";
import { CARDS, FINISHED, payoff, type Card } from "./kuhn";

export type Move = "p" | "b";
// cards[0] belongs to whoever acts first; yourSeat is 0 (first) or 1 (second).
export type Hand = { cards: Card[]; yourSeat: number; history: string };

export function newHand(yourSeat: number): Hand {
  const first = Math.floor(Math.random() * 3);
  const second = (first + 1 + Math.floor(Math.random() * 2)) % 3; // never same as first
  return { cards: [CARDS[first], CARDS[second]], yourSeat, history: "" };
}

export const isOver = (hand: Hand) => FINISHED.includes(hand.history);
export const isYourTurn = (hand: Hand) => !isOver(hand) && hand.history.length % 2 === hand.yourSeat;

// True when the hand is over and the bot opened the betting while holding J.
export function isBluff(hand: Hand): boolean {
  const botSeat = 1 - hand.yourSeat;
  const firstBet = hand.history.indexOf("b");
  return isOver(hand) && hand.cards[botSeat] === "J" && firstBet % 2 === botSeat;
}

// A staged hand for visitors in a hurry: you hold Q or K, the bot holds J and has bet.
export function riggedBluff(): Hand {
  const yours: Card = Math.random() < 0.5 ? "Q" : "K";
  return { cards: ["J", yours], yourSeat: 1, history: "b" };
}

// Chips you win (negative = lose) once the hand is over.
export function yourWinnings(hand: Hand): number {
  const first = payoff(hand.cards[0], hand.cards[1], hand.history);
  return hand.yourSeat === 0 ? first : -first;
}

// The bot uses its average strategy. An untrained spot is a coin flip.
export function botMove(table: Table, hand: Hand, random = Math.random()): Move {
  const card = hand.cards[hand.history.length % 2]; // only the bot's own card
  const rate = betRate(table, card + hand.history) ?? 0.5;
  return random < rate ? "b" : "p";
}
