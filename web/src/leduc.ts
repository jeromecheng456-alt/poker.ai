// Leduc hold'em rules, ported from python/leduc.py, plus one hand against the bot.
// Moves: "f" = fold, "c" = check or call, "r" = bet or raise. "/" separates the two rounds.

export const RANKS = ["J", "Q", "K"] as const; // weakest to strongest
export type Card = (typeof RANKS)[number];
export type Move = "f" | "c" | "r";
export type Policy = Record<string, number[]>; // spot -> chance of each legal move

const DECK: Card[] = [...RANKS, ...RANKS]; // two of each
const ANTE = 1;
const MAX_RAISES = 2; // per round
export const RAISE_SIZES = [2, 4]; // round 1, round 2

const thisRound = (history: string) => history.split("/").at(-1)!;
export const inRound2 = (history: string) => history.includes("/");
export const facingRaise = (history: string) => history.endsWith("r");
export const seatToMove = (history: string) => thisRound(history).length % 2; // seat 0 starts both rounds

export function legalMoves(history: string): Move[] {
  const moves: Move[] = facingRaise(history) ? ["f", "c"] : ["c"];
  const raises = thisRound(history).split("r").length - 1;
  if (raises < MAX_RAISES) moves.push("r");
  return moves;
}

const roundOver = (history: string) => thisRound(history).length >= 2 && history.endsWith("c");
export const isFinished = (history: string) =>
  history.endsWith("f") || (inRound2(history) && roundOver(history));

// Add a move, and open round 2 when round 1 is done.
export function advance(history: string, move: Move): string {
  const next = history + move;
  return roundOver(next) && !isFinished(next) ? next + "/" : next;
}

// Total chips each seat has put in.
export function chipsIn(history: string): [number, number] {
  const chips: [number, number] = [ANTE, ANTE];
  history.split("/").forEach((moves, round) => {
    [...moves].forEach((move, turn) => {
      const player = turn % 2;
      const other = 1 - player;
      if (move === "c") chips[player] = chips[other];
      if (move === "r") chips[player] = chips[other] + RAISE_SIZES[round];
    });
  });
  return chips;
}

// Showdown: the winning seat, or null for a split pot.
function winner([first, second, shared]: Card[]): 0 | 1 | null {
  if (first === second) return null;
  if (first === shared) return 0; // a pair beats any single card
  if (second === shared) return 1;
  return RANKS.indexOf(first) > RANKS.indexOf(second) ? 0 : 1;
}

// Chips seat 0 wins (negative = loses) when the hand is finished.
export function payoff(cards: Card[], history: string): number {
  const chips = chipsIn(history);
  const folder = (thisRound(history).length - 1) % 2;
  const won = history.endsWith("f") ? 1 - folder : winner(cards);
  if (won === null) return 0;
  return won === 0 ? chips[1] : -chips[0];
}

// --- One hand against the bot ---

// cards: seat 0, seat 1, shared. yourSeat is 0 (acts first) or 1.
export type Hand = { cards: Card[]; yourSeat: number; history: string };

export function newHand(yourSeat: number): Hand {
  const deck = [...DECK];
  const draw = () => deck.splice(Math.floor(Math.random() * deck.length), 1)[0];
  return { cards: [draw(), draw(), draw()], yourSeat, history: "" };
}

export const isYourTurn = (hand: Hand) =>
  !isFinished(hand.history) && seatToMove(hand.history) === hand.yourSeat;

export function yourWinnings(hand: Hand): number {
  const first = payoff(hand.cards, hand.history);
  return hand.yourSeat === 0 ? first : 0 - first; // "0 -" avoids -0 on a split
}

// True when the hand is over and the bot raised in round 1 holding J, the worst card.
export function isBluff(hand: Hand): boolean {
  const botSeat = 1 - hand.yourSeat;
  const round1 = hand.history.split("/")[0];
  const botRaised = [...round1].some((move, turn) => move === "r" && turn % 2 === botSeat);
  return isFinished(hand.history) && hand.cards[botSeat] === "J" && botRaised;
}

// The bot sees only its own card, the shared card in round 2, and the moves so far.
export function botMove(policy: Policy, hand: Hand, random = Math.random()): Move {
  const shared = inRound2(hand.history) ? hand.cards[2] : "";
  const chances = policy[hand.cards[seatToMove(hand.history)] + shared + hand.history];
  const moves = legalMoves(hand.history);
  let sum = 0;
  for (let i = 0; i < moves.length; i++) {
    sum += chances[i];
    if (random < sum) return moves[i];
  }
  return moves[chances.indexOf(Math.max(...chances))]; // rounding left a tiny gap
}
