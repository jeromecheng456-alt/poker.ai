import { expect, test } from "vitest";
import { play, type Table } from "../src/cfr";
import { CARDS, type Card } from "../src/kuhn";
import python from "./parity.json";

test("TypeScript matches Python at all 12 spots", () => {
  const table: Table = {};
  // same order as parity.py: JQ, JK, QJ, QK, KJ, KQ
  const deals: Card[][] = CARDS.flatMap((a) => CARDS.filter((b) => b !== a).map((b) => [a, b]));
  for (let i = 0; i < 1000; i++) {
    for (const cards of deals) play(table, cards);
  }

  expect(Object.keys(table).sort()).toEqual(Object.keys(python).sort());
  expect(Object.keys(python)).toHaveLength(12);
  for (const [spot, expected] of Object.entries(python)) {
    const [passed, bet] = table[spot].total;
    expect(passed / (passed + bet), spot).toBeCloseTo(expected[0], 6);
    expect(bet / (passed + bet), spot).toBeCloseTo(expected[1], 6);
  }
});
