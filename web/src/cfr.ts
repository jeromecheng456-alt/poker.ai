import { CARDS, FINISHED, payoff, type Card } from "./kuhn";

// Deal two different random cards and learn from that one hand.
export function trainDeal(table: Table): void {
  const first = Math.floor(Math.random() * 3);
  const second = (first + 1 + Math.floor(Math.random() * 2)) % 3; // never same as first
  play(table, [CARDS[first], CARDS[second]]);
}

// Average bet rate at a spot, or null if it has never been visited.
export function betRate(table: Table, spot: string): number | null {
  if (!table[spot]) return null;
  const [passed, bet] = table[spot].total;
  return passed + bet === 0 ? null : bet / (passed + bet);
}

// What the bot remembers for one spot. Each pair is [pass, bet].
export type Spot = { regret: number[]; total: number[] };
export type Table = Record<string, Spot>;

// Turn regrets into how often to play each move.
export function getStrategy(regrets: number[]): number[] {
  const positive = regrets.map((r) => Math.max(r, 0)); // negative regret counts as 0
  const sum = positive[0] + positive[1];
  if (sum === 0) return [0.5, 0.5]; // no preference yet: split evenly
  return positive.map((p) => p / sum);
}

// Play out every move from here. Returns chips for the player whose turn it is.
export function play(table: Table, cards: Card[], history = "", reach = [1, 1]): number {
  const player = history.length % 2; // 0 = player 1, 1 = player 2
  if (FINISHED.includes(history)) {
    const result = payoff(cards[0], cards[1], history);
    return player === 0 ? result : -result;
  }

  // all this player knows: own card + moves so far
  const spot = (table[cards[player] + history] ??= { regret: [0, 0], total: [0, 0] });
  const strategy = getStrategy(spot.regret);

  const values = ["p", "b"].map((move, i) => {
    const nextReach = [...reach];
    nextReach[player] *= strategy[i];
    // minus: what the opponent wins, I lose
    return -play(table, cards, history + move, nextReach);
  });

  const average = strategy[0] * values[0] + strategy[1] * values[1];
  for (let i = 0; i < 2; i++) {
    spot.regret[i] += reach[1 - player] * (values[i] - average);
    spot.total[i] += reach[player] * strategy[i];
  }
  return average;
}
