import { expect, test } from "vitest";
import { FINISHED, payoff } from "../src/kuhn";

test("all 5 endings pay player 1 correctly", () => {
  // player 1 holds K, player 2 holds J
  const win = FINISHED.map((h) => payoff("K", "J", h));
  expect(win).toEqual([1, 2, 1, 2, -1]);
  // cards swapped: showdowns flip, folds do not
  const lose = FINISHED.map((h) => payoff("J", "K", h));
  expect(lose).toEqual([-1, -2, 1, -2, -1]);
});
