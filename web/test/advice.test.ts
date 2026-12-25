// One test or more for every row of the table in the step 4 spec.
// @ts-expect-error: only tests need Node, so its types are not installed
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { advise, botSeat, replay, type Action, type Table } from "../src/advice";
import { readBot, unzip, type Bot } from "../src/bot6";
import { buildTree, type Node } from "../src/tree6";

const tree = buildTree();
const bot = readBot(tree, await unzip(new Blob([new Uint8Array(readFileSync("public/bot6.bin"))])));

const f: Action = { move: "f" };
const c: Action = { move: "c" };
const r = (dollars: number): Action => ({ move: "r", total: dollars * 100 });
const a = (dollars: number): Action => ({ move: "a", total: dollars * 100 });
const at = (actions: Action[], players = 6) => replay(tree, players, actions);
const table = (more: Partial<Table>): Table =>
  ({ players: 6, me: 3, mine: ["As", "Ah"], board: [], actions: [], ...more });
// A bot with the same chances everywhere, to test the rest of the logic.
const fake = (practice: "never" | "little" | "enough", chances: number[]): Bot => () => ({ practice, chances });

test("bot sizes at a full table: the page is always at the bot's own spot", () => {
  let seed = 1;
  const pick = (n: number) => (seed = (seed * 48271) % 2147483647) % n;
  let flops = 0;
  for (let i = 0; i < 3000; i++) {
    let node: Node = tree.root;
    const actions: Action[] = [];
    while (!node.finished) {
      const state = at(actions);
      expect(state.node?.name, JSON.stringify(actions)).toBe(node.name);
      expect(state.oddSize).toBe(false);
      const i = pick(node.moves.length);
      const letter = node.moves[i];
      const total = node.children[i].hand.bet[node.hand.turn];
      if (letter === "f" || letter === "c") actions.push({ move: letter });
      else actions.push({ move: letter === "a" ? "a" : "r", total });
      node = node.children[i];
      if (node.finished && node.flop) {
        node = node.flop;
        flops++;
      }
    }
  }
  expect(flops).toBeGreaterThan(20);
});

test("two aces, first to act: the trained bot does not fold", () => {
  const advice = advise(tree, bot, table({}));
  expect(advice.practice).toBe("enough");
  expect(advice.options[0].move).not.toBe("f");
  expect(advice.options.reduce((sum, o) => sum + o.chance, 0)).toBeCloseTo(1);
  expect(advice).toMatchObject({ toCall: 100, pot: 150, price: 0.4 });
  expect(advice.winning).toBeGreaterThan(0.45); // about 49% against 5 random hands
  expect(advice.winning).toBeLessThan(0.53);
});

test("fewer players: the seats that act first are empty", () => {
  expect([0, 1, 2, 3].map((seat) => botSeat(seat, 4))).toEqual([0, 1, 2, 5]);
  expect([0, 1].map((seat) => botSeat(seat, 2))).toEqual([1, 2]);
  expect(at([], 5).node!.name).toBe("f");
  expect(at([], 3).node!.name).toBe("fff");
  expect(at([r(3.5), f, c], 4).hand.round).toBe(0);
  expect(at([r(3.5), f, f, c], 4).node!.name).toBe("750,4650:"); // $3.50 twice + $0.50
});

test("2 players: a move before the flop, none after it", () => {
  expect(at([], 2).node!.name).toBe("ffff");
  const state = at([c, c], 2);
  expect(state.hand.turn).toBe(1); // the big blind acts first after the flop
  expect(state.node).toBeNull();
  expect(state.why).toMatch(/only 2 players/);
});

test("odd sizes before the flop: nearest size, marked when far off", () => {
  expect(at([r(3)])).toMatchObject({ node: { name: "p" }, oddSize: false });
  expect(at([r(2)])).toMatchObject({ node: { name: "p" }, oddSize: false });
  expect(at([r(10)])).toMatchObject({ node: { name: "p" }, oddSize: true });
  expect(at([r(20)])).toMatchObject({ node: { name: "a" }, oddSize: true });
  expect(at([r(40)])).toMatchObject({ node: { name: "a" }, oddSize: false });
  expect(at([a(120)])).toMatchObject({ node: { name: "a" }, oddSize: false });
});

const headsUp = [r(3.5), f, f, f, f, c]; // the big blind calls, pot $7.50

test("odd sizes after the flop: compared by share of the pot", () => {
  const flop = "750,4650:";
  expect(at(headsUp).node!.name).toBe(flop);
  expect(at([...headsUp, r(2.5)]).node!.name).toBe(flop + "q"); // a third of the pot
  expect(at([...headsUp, r(3.5)])).toMatchObject({ node: { name: flop + "h" }, oddSize: false });
  expect(at([...headsUp, r(7.5)])).toMatchObject({ node: { name: flop + "h" }, oddSize: true });
  expect(at([...headsUp, r(40)]).node!.name).toBe(flop + "a");
  expect(at([...headsUp, c, r(2), c]).node!.name).toBe(flop + "cqc/"); // on to the turn
});

test("the flop uses the nearest pot, and none above $27", () => {
  const raised = (dollars: number) => at([r(dollars), f, f, f, f, c]);
  expect(raised(5)).toMatchObject({ node: { name: "1050,4550:" }, hand: { pot: 1050 }, oddSize: false });
  expect(raised(10).node!.name).toBe("1800,4300:"); // real pot $20.50
  expect(raised(15).node).toBeNull();
  expect(raised(15).why).toMatch(/bigger than any flop/);
});

test("suggested bets come from the real pot, in steps of $0.50", () => {
  const board = ["2c", "7d", "Jh"];
  const actions = [r(10), f, f, f, f, c]; // real pot $20.50, the bot thinks $18
  const advice = advise(tree, fake("enough", [0.1, 0.2, 0.6, 0.1]), table({ me: 2, board, actions }));
  expect(advice.options.map((o) => [o.move, o.total])).toEqual(
    [["r", 1050], ["r", 500], ["c", undefined], ["a", undefined]]);
  const first = advise(tree, fake("enough", [0, 0, 1, 0]), table({}));
  expect(first.options[0]).toMatchObject({ move: "r", total: 350 });
});

test("3 or more players on the flop: no bot move, but winning chance and price", () => {
  const actions = [r(3.5), c, f, f, f, c, r(5)];
  const advice = advise(tree, bot, table({ actions, board: ["2c", "7d", "Jh"] }));
  expect(advice.options).toEqual([]);
  expect(advice.why).toMatch(/3 or more/);
  expect(advice).toMatchObject({ pot: 1600, toCall: 500 }); // $11 + $5
  expect(advice.price).toBeCloseTo(5 / 21);
  expect(advice.winning).toBeGreaterThan(0.6);
  // Still no move when one of them folds later: the bot never saw this flop.
  expect(at([...actions, c, f]).node).toBeNull();
});

test("a re-raise the bot does not know", () => {
  const small = at([r(3.5), r(12)]);
  expect(small.node).toBeNull();
  expect(small.why).toMatch(/re-raise/);
  expect(at([r(3.5), r(25)]).node!.name).toBe("pa"); // half of $50 counts as all-in
  // The bot is back on a 2-player flop when the pot is not too big.
  expect(at([r(3.5), r(12), f, f, f, f, c]).node!.name).toBe("1800,4300:"); // pot $25.50
  // After the flop it is gone for the rest of the hand.
  const later = at([...headsUp, r(3.5), r(10), c]);
  expect(later.node).toBeNull();
  expect(later.why).toMatch(/re-raise/);
});

test("bets the bot counted as all-in", () => {
  expect(at([r(30), r(60)]).node!.name).toBe("ac"); // raising an all-in is like calling it
  const flop = at([...headsUp, r(40), c]); // the bot is done, but the real players go on
  expect(flop.node).toBeNull();
  expect(flop.why).toMatch(/all-in/);
});

test("short all-ins: a call when small, and nobody left to raise", () => {
  expect(at([r(3.5), a(2)]).node!.name).toBe("pc");
  const actions = [a(8), f, f, f, f];
  const advice = advise(tree, fake("enough", [0.3, 0.3, 0.4]), table({ me: 2, actions }));
  expect(advice.options.map((o) => o.move)).toEqual(["c", "f"]); // all-in counts as calling
  expect(advice.options[0].chance).toBeCloseTo(0.7);
  expect(advice.toCall).toBe(700);
});

test("practice is passed on, and never seen means no move", () => {
  expect(advise(tree, fake("little", [1, 0, 0, 0]), table({})).practice).toBe("little");
  const never = advise(tree, fake("never", [0, 0, 0, 0]), table({}));
  expect(never.options).toEqual([]);
  expect(never.why).toMatch(/never practised/);
});

test("advice needs my turn and all the cards", () => {
  expect(() => advise(tree, bot, table({ me: 4 }))).toThrow(/not my turn/);
  expect(() => advise(tree, bot, table({ me: 2, actions: headsUp }))).toThrow(/cards are missing/);
});

test("any real hand can be replayed without breaking", () => {
  let seed = 7;
  const pick = (n: number) => (seed = (seed * 48271) % 2147483647) % n;
  let moves = 0;
  for (let i = 0; i < 4000; i++) {
    const players = 2 + pick(5);
    const actions: Action[] = [];
    for (let state = at(actions, players); !state.hand.finished; state = at(actions, players)) {
      const { hand, node, why } = state;
      expect(node === null, JSON.stringify(actions)).toBe(why !== "");
      if (node) {
        expect(hand.toCall(hand.turn) > 0).toBe(node.moves.includes("f"));
        moves++;
      }
      const legal = hand.legalMoves();
      const smallest = hand.raiseRange()[0];
      const choice = pick(8);
      if (choice === 0 && legal.includes("f")) actions.push(f);
      else if (choice === 1 && legal.includes("r")) {
        actions.push({ move: "r", total: smallest + pick(1500) });
      } else if (choice === 2 && legal.includes("r")) {
        actions.push({ move: "a", total: hand.bet[hand.turn] + 1 + pick(6000) });
      } else actions.push(c);
    }
  }
  expect(moves).toBeGreaterThan(5000);
});
