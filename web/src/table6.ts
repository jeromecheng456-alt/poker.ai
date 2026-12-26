// One hand of 6-player hold'em, you against five copies of the trained bot.
// Same game as python/play6.py: with 3 or more players on the flop the best hand just wins.
import type { Bot } from "./bot6";
import { DECK, group, score } from "./holdem-cards";
import { BUY_IN, Hand } from "./holdem";
import { knownRaises, type Letter, type Node, type Tree } from "./tree6";

export const PLAYERS = 6;
const CARDS_OUT = [0, 3, 4, 5]; // board cards on the table in each round

export type Game = {
  me: number; // my seat. Seat 0 is always the dealer, so my seat changes every hand
  cards: string[][]; // two for each seat
  board: string[]; // all five, see boardShown
  hand: Hand; // the real money
  node: Node; // the same point in the betting lines the bot knows
  weakBet?: { player: number; round: number }; // a bot's last bet, if its hand was weak
};

export type Option = { letter: Letter; total: number }; // total to raise to, 0 for fold and call

export function deal(tree: Tree, me: number, random = Math.random): Game {
  const deck = [...DECK];
  for (let i = 0; i < 2 * PLAYERS + 5; i++) { // shuffle only the cards we need
    const j = i + Math.floor(random() * (deck.length - i));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }
  return {
    me,
    cards: Array.from({ length: PLAYERS }, (_, p) => deck.slice(2 * p, 2 * p + 2)),
    board: deck.slice(2 * PLAYERS, 2 * PLAYERS + 5),
    hand: new Hand(Array(PLAYERS).fill(BUY_IN)),
    node: tree.root,
  };
}

export const isOver = (game: Game) => game.node.finished;
export const isMyTurn = (game: Game) => !isOver(game) && game.hand.turn === game.me;

// The board cards everyone can see. A showdown needs all five.
export function boardShown(game: Game): string[] {
  const showdown = isOver(game) && game.hand.alive.length > 1;
  return game.board.slice(0, showdown ? 5 : CARDS_OUT[game.node.round]);
}

// The moves allowed now, in the bet sizes the bot knows.
export function options({ hand, node }: Game): Option[] {
  const raised = /[pqh]/.test(node.name.split("/").at(-1)!); // one sized raise per round
  const totals = new Map(node.moves.includes("a")
    ? knownRaises(hand, raised).map(([total, letter]) => [letter, total]) : []);
  return node.moves.map((letter) => ({ letter, total: totals.get(letter) ?? 0 }));
}

export function play(game: Game, letter: Letter): void {
  const option = options(game).find((o) => o.letter === letter);
  if (!option) throw new Error(`${letter} is not allowed here`);
  game.hand.play(letter === "f" || letter === "c" ? letter : "r", option.total);
  const next = game.node.children[game.node.moves.indexOf(letter)];
  game.node = next.flop ?? next; // two players left: on to their flop game
}

// The bot whose turn it is makes a move. It only looks at its own cards and the board so far.
export function playBot(game: Game, bot: Bot, random = Math.random): Letter {
  const { hand, node, cards } = game;
  const player = hand.turn;
  const own = group(cards[player], boardShown(game), random);
  const { chances } = bot(node, own);
  let pick = random() * chances.reduce((a, b) => a + b, 0);
  const index = chances.findIndex((chance) => (pick -= chance) < 0);
  const letter = node.moves[Math.max(0, index)]; // never practised: check, or fold to a bet
  if (node.round > 0 && letter !== "f" && letter !== "c") {
    // Weak: under 40% to beat one random hand, and no strong draw.
    game.weakBet = /^[0-3]$/.test(own) ? { player, round: node.round } : undefined;
  }
  play(game, letter);
  return letter;
}

// When the hand is over: what each seat gets back, and its best five cards as a number.
export function result(game: Game): { won: number[]; scores: number[] } {
  const scores = game.cards.map((cards) => score([...cards, ...game.board]));
  return { won: game.hand.payout(scores), scores };
}
