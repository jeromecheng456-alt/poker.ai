// Every betting line the 6-player bot knows, ported from python/tree6.py and tree.py.
// Preflop: "f" fold, "c" check or call, "p" full pot raise (one per hand), "a" all-in.
// Flop on, 2 players only: "f", "c", "q" 1/4 pot, "h" half pot (one sized raise per round), "a".
import { BUY_IN, Hand, type Move } from "./holdem";

export type Letter = "f" | "c" | "p" | "q" | "h" | "a";

export type Node = {
  name: string;
  hand: Hand; // the betting so far, in the bot's own bet sizes
  round: number;
  finished: boolean; // on a preflop node: the preflop betting is over
  moves: Letter[];
  children: Node[];
  pair?: [number, number]; // the two seats of a flop game, first to act first
  flop?: Node; // on a preflop node: the 2-player game that follows
};

export type Tree = { root: Node; flops: Node[] }; // flop games from smallest to biggest pot

// The raises the bot knows here, as [total, letter]. Equal totals count once.
export function knownRaises(hand: Hand, raised: boolean): [number, Letter][] {
  const [smallest, allIn] = hand.raiseRange();
  const sizes: [Letter, number][] = hand.round === 0 ? [["p", 1]] : [["q", 0.25], ["h", 0.5]];
  const totals = new Map<number, Letter>();
  if (!raised) {
    const pot = hand.pot + hand.toCall(hand.turn);
    for (const [letter, size] of sizes) {
      const total = Math.max(smallest, hand.high + Math.floor(size * pot));
      if (total < 0.8 * allIn) totals.set(total, letter); // bigger than that is played as all-in
    }
  }
  totals.set(allIn, "a");
  return [...totals];
}

// Each move the bot knows here: its letter, the hand after it, and if it was a raise.
function nextHands(hand: Hand, raised: boolean): [Letter, Hand, boolean][] {
  const legal = hand.legalMoves();
  const options: [Letter, Move, number][] = [];
  if (legal.includes("f")) options.push(["f", "f", 0]);
  options.push(["c", "c", 0]);
  if (legal.includes("r")) {
    for (const [total, letter] of knownRaises(hand, raised)) options.push([letter, "r", total]);
  }
  return options.map(([letter, move, total]) => {
    const after = hand.copy();
    after.play(move, total);
    return [letter, after, move === "r"];
  });
}

function buildFlop(hand: Hand, name: string, pair: [number, number], raised = false): Node {
  const node: Node = { name, hand, round: hand.round, finished: hand.finished, moves: [], children: [], pair };
  if (hand.finished) return node;
  for (const [letter, after, isRaise] of nextHands(hand, raised)) {
    const newRound = after.round !== hand.round;
    node.moves.push(letter);
    node.children.push(buildFlop(after, name + letter + (newRound ? "/" : ""), pair,
      !newRound && (raised || isRaise)));
  }
  return node;
}

export function buildTree(): Tree {
  const flops = new Map<string, Node>(); // lines with the same pot and money left share a game
  function preflop(hand: Hand, name: string, raised: boolean): Node {
    const finished = hand.finished || hand.round > 0;
    const node: Node = { name, hand, round: 0, finished, moves: [], children: [] };
    if (!finished) {
      for (const [letter, after, isRaise] of nextHands(hand, raised)) {
        node.moves.push(letter);
        node.children.push(preflop(after, name + letter, raised || isRaise));
      }
    } else if (!hand.finished && hand.alive.length === 2) {
      const first = hand.turn;
      node.pair = [first, hand.others(first)[0]];
      const key = `${hand.pot},${hand.stacks[first]}:`;
      if (!flops.has(key)) flops.set(key, buildFlop(hand, key, node.pair));
      node.flop = flops.get(key);
    }
    return node;
  }
  const root = preflop(new Hand(Array(6).fill(BUY_IN)), "", false);
  return { root, flops: [...flops.values()].sort((a, b) => a.hand.pot - b.hand.pot) };
}

// This node and every node after it, without going into the 2-player flop games.
export function* walk(node: Node): Generator<Node> {
  yield node;
  for (const child of node.children) yield* walk(child);
}
