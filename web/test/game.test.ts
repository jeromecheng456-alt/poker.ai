import { expect, test } from "vitest";
import { botMove, isOver, isYourTurn, yourWinnings, type Hand } from "../src/game";

// first player holds K, second holds J
const hand = (history: string, yourSeat: number): Hand => ({ cards: ["K", "J"], history, yourSeat });

test("all 5 endings pay you correctly from both seats", () => {
  const endings = ["pp", "bb", "bp", "pbb", "pbp"];
  expect(endings.map((h) => yourWinnings(hand(h, 0)))).toEqual([1, 2, 1, 2, -1]);
  expect(endings.map((h) => yourWinnings(hand(h, 1)))).toEqual([-1, -2, -1, -2, 1]);
  expect(endings.every((h) => isOver(hand(h, 0)))).toBe(true);
});

test("turns alternate", () => {
  expect(isYourTurn(hand("", 0))).toBe(true);
  expect(isYourTurn(hand("", 1))).toBe(false);
  expect(isYourTurn(hand("p", 1))).toBe(true);
  expect(isYourTurn(hand("pb", 0))).toBe(true);
  expect(isYourTurn(hand("pp", 0))).toBe(false);
});

test("bot decides from its own card and spot", () => {
  const table = { Jb: { regret: [0, 0], total: [1, 0] } }; // J facing a bet: always fold
  expect(botMove(table, hand("b", 0), 0)).toBe("p");
});
