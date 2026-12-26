// The 6-player table: real money and the bot's betting lines must stay in step.
// @ts-expect-error: only this test needs Node, so its types are not installed
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { readBot, unzip } from "../src/bot6";
import { BUY_IN, type Hand } from "../src/holdem";
import { buildTree, type Letter } from "../src/tree6";
import { boardShown, deal, isMyTurn, isOver, options, play, playBot, result, type Game } from "../src/table6";

const tree = buildTree();
const bot = readBot(tree, await unzip(new Blob([readFileSync("public/bot6.bin")])));

// 0 = first to act after the flop. The dealer, seat 0, is last.
const place = (hand: Hand) => [...hand.alive].sort((a, b) => ((a + 5) % 6) - ((b + 5) % 6)).indexOf(hand.turn);

function checkTurn({ hand, node }: Game): void {
  // Lines with the same money share a flop game, so compare places in the pair, not seats.
  if (node.pair) expect(place(hand)).toBe(place(node.hand));
  else expect(hand.turn).toBe(node.hand.turn);
  expect(hand.pot).toBe(node.hand.pot);
  expect(hand.legalMoves().includes("r")).toBe(node.moves.includes("a"));
}

function checkEnd(game: Game): void {
  const { won } = result(game);
  expect(won.reduce((a, b) => a + b, 0)).toBe(game.hand.pot);
  expect(Math.max(...game.hand.paid)).toBeLessThanOrEqual(BUY_IN);
  if (game.hand.alive.length > 1) expect(boardShown(game)).toHaveLength(5);
}

test("5,000 hands of random moves stay legal and pay out the whole pot", () => {
  let flops = 0;
  for (let i = 0; i < 5_000; i++) {
    const game = deal(tree, i % 6);
    expect(new Set([...game.cards.flat(), ...game.board]).size).toBe(17);
    while (!isOver(game)) {
      checkTurn(game);
      const allowed = options(game);
      play(game, allowed[Math.floor(Math.random() * allowed.length)].letter);
      if (game.node.round > 0) flops++;
    }
    checkEnd(game);
  }
  expect(flops).toBeGreaterThan(100);
}, 30_000);

test("300 hands against the bots: they know every spot and never act for me", () => {
  let mine = 0;
  for (let i = 0; i < 300; i++) {
    const game = deal(tree, i % 6);
    while (!isOver(game)) {
      checkTurn(game);
      if (isMyTurn(game)) {
        mine++;
        play(game, "c");
      } else {
        playBot(game, bot);
      }
    }
    checkEnd(game);
  }
  expect(mine).toBeGreaterThan(200);
}, 120_000);

test("everyone folds: the big blind wins the small blind", () => {
  const game = deal(tree, 0);
  for (const letter of "fffff") play(game, letter as Letter);
  expect(isOver(game)).toBe(true);
  expect(boardShown(game)).toEqual([]);
  expect(result(game).won).toEqual([0, 0, 150, 0, 0, 0]);
});

test("first raise is to $3.50, and three callers see all five cards without more betting", () => {
  const game = deal(tree, 0);
  expect(options(game)).toEqual([
    { letter: "f", total: 0 }, { letter: "c", total: 0 }, { letter: "p", total: 350 }, { letter: "a", total: 5000 },
  ]);
  for (const letter of "pccfff") play(game, letter as Letter);
  expect(isOver(game)).toBe(true);
  expect(boardShown(game)).toHaveLength(5);
  expect(game.hand.pot).toBe(3 * 350 + 150);
});

test("two players on the flop keep betting, one card at a time", () => {
  const game = deal(tree, 0);
  for (const letter of "pfffcf") play(game, letter as Letter); // small blind calls the raise
  expect(isOver(game)).toBe(false);
  expect(boardShown(game)).toHaveLength(3);
  expect(game.hand.turn).toBe(1);
  expect(options(game).map((o) => o.letter)).toEqual(["c", "q", "h", "a"]);
  for (const letter of "cc") play(game, letter as Letter);
  expect(boardShown(game)).toHaveLength(4);
});
