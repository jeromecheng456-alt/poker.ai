// Turns what really happened at the table into the nearest spot the bot knows, and gives its move.
// The whole hand is replayed from the list of moves every time, so undo is just a shorter list.
import type { Bot, Practice } from "./bot6";
import { equity, group } from "./holdem-cards";
import { BUY_IN, Hand } from "./holdem";
import { knownRaises, type Letter, type Node, type Tree } from "./tree6";

// Totals are cents put in during this round. "a" is all-in: the real amount, also when it is short.
export type Action = { move: "f" | "c" } | { move: "r" | "a"; total: number };

export type Table = {
  players: number; // 2 to 6
  me: number; // my seat: 0 = dealer, then going left
  mine: string[];
  board: string[];
  actions: Action[];
};

export type Option = { move: "f" | "c" | "r" | "a"; total?: number; chance: number };

export type Advice = {
  options: Option[]; // most likely first, empty when there is no bot move
  practice?: Practice;
  why?: string; // why there is no bot move
  oddSize: boolean; // a bet was at least 2 times bigger or smaller than the size used for it
  winning: number; // chance of winning against random hands
  toCall: number;
  pot: number;
  price: number; // share of the final pot I pay to call; calling needs more than this to pay off
};

export type State = {
  hand: Hand; // the real betting
  node: Node | null; // where the bot is, or null when it has no move here
  why: string;
  oddSize: boolean;
};

const PLENTY = 100_000_000; // real stacks are never asked, so nobody runs out unless they say all-in
const ALL_IN_FROM = BUY_IN / 2; // a re-raise the bot does not know counts as all-in from here
const BIGGEST_POT = 2700; // the bot's biggest flop pot is $18
const CHIP = 50; // suggested bets are rounded to $0.50
export const BOARD_CARDS = [0, 3, 4, 5];

const WHY = {
  many: "3 or more players saw the flop. The bot has no strategy here.",
  two: "With only 2 players at the table, the bot has no strategy after the flop.",
  pot: "The pot is bigger than any flop the bot knows.",
  raise: "The bot does not know this re-raise.",
  allIn: "The bot counted a big bet as all-in, so it has no move after it.",
  lost: "The betting went a way the bot does not know.",
  never: "The bot never practised this spot.",
};

// Empty seats are the ones that act first, and they fold before the hand starts.
// With 2 players the dealer is the small blind.
export function botSeat(seat: number, players: number): number {
  if (players === 2) return seat + 1;
  return seat < 3 ? seat : seat + 6 - players;
}

const child = (node: Node, letter: Letter): Node | null =>
  node.children[node.moves.indexOf(letter)] ?? null;

// How many times bigger one size is than the other, at least 1.
const timesOff = (a: number, b: number) => Math.max(a / b, b / a);

// Size of a raise: the total before the flop, the share of the pot after it.
function sizeOf(hand: Hand, total: number): number {
  if (hand.round === 0) return total;
  return (total - hand.high) / (hand.pot + hand.toCall(hand.turn));
}

// The bot's letter for a real raise, or null if it knows nothing like it.
function nearestRaise(node: Node, hand: Hand, total: number): { letter: Letter | null; odd: boolean } {
  if (!node.moves.includes("a")) {
    // Everyone is all-in for the bot already, so raising again is the same as calling.
    return { letter: "c", odd: false };
  }
  const thisRound = node.name.split(/[/:]/).at(-1)!;
  if (/[pqh]/.test(thisRound)) { // a re-raise: the bot only knows all-in
    const inPot = hand.paid[hand.turn] - hand.bet[hand.turn] + total;
    return { letter: inPot >= ALL_IN_FROM ? "a" : null, odd: false };
  }
  const real = sizeOf(hand, total);
  const [[letter, off]] = knownRaises(node.hand, false)
    .map(([known, letter]): [Letter, number] => [letter, timesOff(real, sizeOf(node.hand, known))])
    .sort((a, b) => a[1] - b[1]);
  // A bigger all-in than $50 is still just all-in.
  return { letter, odd: off >= 2 && !(letter === "a" && total >= BUY_IN) };
}

// Is the bot waiting for the same player, in the same round, as the real table?
function inStep(node: Node, hand: Hand, players: number, pair: number[]): boolean {
  if (node.finished || node.round !== hand.round) return false;
  if (node.round === 0) return node.hand.turn === botSeat(hand.turn, players);
  return node.pair!.indexOf(node.hand.turn) === pair.indexOf(hand.turn);
}

export function replay(tree: Tree, players: number, actions: Action[]): State {
  const hand = new Hand(Array(players).fill(PLENTY));
  let node: Node | null = tree.root;
  let why = "";
  let oddSize = false;
  let pair: number[] = [];
  const empty = players === 2 ? 4 : 6 - players;
  for (let i = 0; i < empty; i++) node = child(node!, "f");

  for (const action of actions) {
    const player = hand.turn;
    if (player < 0) throw new Error("the betting is already over");
    let raise = 0;
    if ("total" in action) {
      if (action.move === "a") hand.stacks[player] = action.total - hand.bet[player];
      if (action.total > hand.bet[player] + hand.toCall(player)) raise = action.total;
    }
    const move = action.move === "f" ? "f" : raise ? "r" : "c";

    let letter: Letter | null = move === "r" ? null : move;
    if (node && raise) {
      const nearest = nearestRaise(node, hand, raise);
      letter = nearest.letter;
      oddSize ||= nearest.odd;
      if (!letter) why = WHY.raise;
    }
    const countedAllIn = node?.name.split(/[/:]/).at(-1)!.includes("a") || letter === "a";
    node = node && letter ? child(node, letter) : null;

    const round = hand.round;
    hand.play(move, raise);
    if (hand.finished) return { hand, node: null, why: "", oddSize };

    if (round === 0 && hand.round === 1) { // the flop: start the bot's game with the nearest pot
      pair = [hand.turn, ...hand.others(hand.turn)];
      oddSize = false;
      why = players === 2 ? WHY.two : pair.length > 2 ? WHY.many : hand.pot > BIGGEST_POT ? WHY.pot : "";
      const distance = (game: Node) => Math.abs(game.hand.pot - hand.pot);
      node = why ? null : tree.flops.reduce((a, b) => (distance(b) < distance(a) ? b : a));
    } else if (node && !inStep(node, hand, players, pair)) {
      node = null;
      why = countedAllIn ? WHY.allIn : WHY.lost;
    }
  }
  return { hand, node, why, oddSize };
}

// The real total for a raise the bot wants, worked out from the real pot.
function realTotal(hand: Hand, letter: "p" | "q" | "h"): number {
  const size = { p: 1, q: 0.25, h: 0.5 }[letter];
  const total = hand.high + size * (hand.pot + hand.toCall(hand.turn));
  const smallest = Math.ceil(hand.raiseRange()[0] / CHIP) * CHIP;
  return Math.max(smallest, Math.round(total / CHIP) * CHIP);
}

function realOptions(hand: Hand, moves: Letter[], chances: number[]): Option[] {
  const options: Option[] = [];
  const canRaise = hand.legalMoves().includes("r");
  moves.forEach((letter, i) => {
    // If nobody can answer a raise, raising is the same as calling.
    const move = letter === "f" || letter === "a" ? letter : letter === "c" ? "c" : "r";
    const real = move !== "f" && !canRaise ? "c" : move;
    const total = real === "r" ? realTotal(hand, letter as "p" | "q" | "h") : undefined;
    const same = options.find((option) => option.move === real && option.total === total);
    if (same) same.chance += chances[i];
    else options.push({ move: real, total, chance: chances[i] });
  });
  const sum = options.reduce((all, option) => all + option.chance, 0); // 1, apart from rounding
  return options.map((option) => ({ ...option, chance: option.chance / sum }))
    .sort((a, b) => b.chance - a.chance);
}

// My move. Only call this on my turn, with the right number of board cards.
export function advise(tree: Tree, bot: Bot, table: Table, random = Math.random): Advice {
  const { players, me, mine, board, actions } = table;
  const { hand, node, why, oddSize } = replay(tree, players, actions);
  if (hand.turn !== me) throw new Error("it is not my turn");
  if (mine.length !== 2 || board.length !== BOARD_CARDS[hand.round]) throw new Error("cards are missing");

  const toCall = hand.toCall(me);
  const advice: Advice = {
    options: [], why, oddSize, toCall, pot: hand.pot, price: toCall / (hand.pot + toCall),
    winning: equity(mine, board, hand.others(me).length, 10_000, random),
  };
  if (!node) return advice;
  const { practice, chances } = bot(node, group(mine, board, random));
  if (practice === "never") return { ...advice, practice, why: WHY.never };
  return { ...advice, practice, options: realOptions(hand, node.moves, chances) };
}
