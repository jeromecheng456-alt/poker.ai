import { expect, test } from "vitest";
import {
  advance, botMove, inRound2, isBluff, isFinished, legalMoves, newHand, payoff, RANKS,
  yourWinnings, type Card, type Hand, type Policy,
} from "../src/leduc";
import trained from "../src/leduc-policy.json";
import python from "./leduc-payoffs.json";

const policy: Policy = trained.policy;

// Walk every betting line: the ones that end, and the ones where someone must act.
const endings: string[] = [];
const decisions: string[] = [];
function walk(history: string): void {
  if (isFinished(history)) return void endings.push(history);
  decisions.push(history);
  for (const move of legalMoves(history)) walk(advance(history, move));
}
walk("");

test("payoffs match Python for all 49 endings and 24 deals", () => {
  expect(endings.sort()).toEqual(Object.keys(python).sort());
  expect(endings).toHaveLength(49);
  for (const [history, deals] of Object.entries(python)) {
    expect(Object.keys(deals)).toHaveLength(24);
    for (const [cards, chips] of Object.entries(deals)) {
      expect(payoff([...cards] as Card[], history), `${cards} ${history}`).toBe(chips);
    }
  }
});

test("the bot has a full strategy for all 288 spots", () => {
  const spots = decisions.flatMap((history) =>
    RANKS.flatMap((card) =>
      (inRound2(history) ? RANKS : [""]).map((shared) => ({ spot: card + shared + history, history }))));
  expect(Object.keys(policy).sort()).toEqual(spots.map((s) => s.spot).sort());
  expect(spots).toHaveLength(288);
  for (const { spot, history } of spots) {
    expect(policy[spot], spot).toHaveLength(legalMoves(history).length);
    expect(policy[spot].reduce((a, b) => a + b), spot).toBeCloseTo(1, 3);
  }
});

test("the bot picks moves by their chances and never peeks", () => {
  const hand: Hand = { cards: ["K", "Q", "J"], yourSeat: 1, history: "" };
  const fake: Policy = { K: [0.25, 0.75], KJ: [], "KJcc/": [1, 0] };
  expect(botMove(fake, hand, 0.2)).toBe("c");
  expect(botMove(fake, hand, 0.3)).toBe("r");
  expect(botMove(fake, { ...hand, history: "cc/" }, 0.9)).toBe("c"); // round 2 uses the shared card
});

test("a bluff is the bot raising with J in round 1", () => {
  // you sit first holding K; the bot sits second holding J
  const bluff = (history: string) => isBluff({ cards: ["K", "J", "Q"], yourSeat: 0, history });
  expect(bluff("crf")).toBe(true);
  expect(bluff("rrc/cc")).toBe(true);
  expect(bluff("rc/cc")).toBe(false); // only called
  expect(bluff("cc/crc")).toBe(false); // raised in round 2 only
  expect(bluff("cr")).toBe(false); // hand not over yet
});

test("winnings flip with the seat, and deals use a real deck", () => {
  const cards: Card[] = ["K", "J", "Q"];
  expect(yourWinnings({ cards, yourSeat: 0, history: "rc/cc" })).toBe(3);
  expect(yourWinnings({ cards, yourSeat: 1, history: "rc/cc" })).toBe(-3);
  for (let i = 0; i < 500; i++) {
    expect(new Set(newHand(0).cards).size).toBeGreaterThan(1); // never three of a kind
  }
});
