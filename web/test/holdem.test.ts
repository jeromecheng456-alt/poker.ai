// The TypeScript hold'em code must give the same answers as Python (python/reference6.py).
// @ts-expect-error: only this test needs Node, so its types are not installed
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { equity, group, DECK, handType, score, strongDraw } from "../src/holdem-cards";
import { Hand, type Move } from "../src/holdem";
import { buildTree, walk, type Node } from "../src/tree6";
import { groupsFor, readBot, unzip } from "../src/bot6";
import python from "./holdem-reference.json";

const tree = buildTree();
const games = [tree.root, ...tree.flops];

test("hand scoring matches Python on 3,000 showdowns", () => {
  for (const [text, type, result] of python.pairs as [string, number, number][]) {
    const cards = text.split(" ");
    const a = score([...cards.slice(0, 2), ...cards.slice(4)]);
    const b = score([...cards.slice(2, 4), ...cards.slice(4)]);
    expect([handType(a), Math.sign(a - b)], text).toEqual([type, result]);
  }
});

test("strong draws match Python on 1,500 flops and turns", () => {
  for (const [text, strong] of python.draws as [string, boolean][]) {
    const cards = text.split(" ");
    expect(strongDraw(cards.slice(0, 2), cards.slice(2)), text).toBe(strong);
  }
});

test("chance of winning matches Python within 3 points", () => {
  for (const [text, opponents, chance] of python.equity as [string, number, number][]) {
    const cards = text.split(" ");
    const mine = equity(cards.slice(0, 2), cards.slice(2), opponents);
    expect(Math.abs(mine - chance), `${text} against ${opponents}`).toBeLessThan(0.03);
  }
}, 60_000);

test("hand groups: 169 starting hands, tenths later", () => {
  const seen = new Set(DECK.flatMap((a) => DECK.filter((b) => b !== a).map((b) => group([a, b]))));
  expect([...seen].sort()).toEqual([...groupsFor(tree.root)].sort());
  expect(group(["As", "Ah"], ["Ad", "Ac", "2h"])).toBe("9");
  expect(group(["2c", "3d"], ["As", "Ks", "Qs", "Js", "9h"])).toBe("0");
  expect(group(["As", "Ks"], ["2s", "7s", "Jh"])).toMatch(/^\dd$/); // flush draw
});

test("betting rules match Python on 1,500 random hands", () => {
  for (const { stacks, dealer, steps, paid, scores, won } of python.hands) {
    const hand = new Hand(stacks, dealer);
    for (const [turn, round, legal, low, high, move, total] of steps) {
      expect([hand.turn, hand.round, hand.legalMoves().join(""), ...hand.raiseRange()])
        .toEqual([turn, round, legal, low, high]);
      hand.play(move as Move, total as number);
    }
    expect(hand.finished).toBe(true);
    expect(hand.paid).toEqual(paid);
    expect(hand.payout(scores)).toEqual(won);
  }
});

// The same text per betting situation as tree_lines in python/reference6.py.
function line(node: Node): string {
  const { name, moves, hand, pair } = node;
  if (name.includes(":")) {
    const end = [[1, 0], [0, 0], [0, 1]].map((points) => {
      const scores = Array(6).fill(0);
      pair!.forEach((seat, i) => { scores[seat] = points[i]; });
      const won = hand.payout(scores);
      return pair!.map((seat) => won[seat] - hand.paid[seat]);
    });
    const player = node.finished ? "None" : pair!.indexOf(hand.turn);
    return `${name}|${moves.join("")}|${player}|${node.finished ? JSON.stringify(end) : ""}`;
  }
  return `${name}|${moves.join("")}|${node.finished ? "None" : hand.turn}|${JSON.stringify(hand.paid)}`;
}

test("every betting line matches Python, in the same order", async () => {
  const lines = games.flatMap((game) => [...walk(game)].map(line));
  expect(lines).toHaveLength(python.tree.lines);
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(lines.join("\n")));
  const hex = [...new Uint8Array(hash)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  expect(hex).toBe(python.tree.sha256);
});

test("the strategy file gives Python's chances on 3,000 spots", async () => {
  const zipped = new Uint8Array(readFileSync("public/bot6.bin"));
  const bot = readBot(tree, await unzip(new Blob([zipped])));
  const nodes = new Map(games.flatMap((game) => [...walk(game)].map((node) => [node.name, node])));
  for (const [name, practice, chances] of python.spots as [string, string, number[]][]) {
    const [line, hand] = name.split(" ");
    const found = bot(nodes.get(line)!, hand);
    expect(found.practice, name).toBe(practice);
    expect(found.chances).toHaveLength(chances.length);
    found.chances.forEach((p, i) => expect(Math.abs(p - chances[i]), name).toBeLessThan(0.0021));
  }
});
