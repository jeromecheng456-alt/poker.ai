// Cards, hand scoring, chance of winning and hand groups for hold'em.
// Ported from python/cards.py, equity.py and groups.py. A card is rank + suit, like "As" or "Td".

export const RANKS = "23456789TJQKA"; // weakest to strongest
export const SUITS = "cdhs";
export const DECK = [...RANKS].flatMap((rank) => [...SUITS].map((suit) => rank + suit));
export const HAND_NAMES = ["high card", "pair", "two pair", "three of a kind", "straight",
  "flush", "full house", "four of a kind", "straight flush"];

const value = (card: string) => RANKS.indexOf(card[0]) + 2; // "2" -> 2, "A" -> 14

// Top card of the best straight, or 0. has[v] says if value v is there.
function straightHigh(has: boolean[]): number {
  let run = has[14] ? 1 : 0; // the ace also counts as 1, for A-2-3-4-5
  let high = 0;
  for (let v = 2; v <= 14; v++) {
    run = has[v] ? run + 1 : 0;
    if (run >= 5) high = v;
  }
  return high;
}

function valuesPresent(cards: string[]): boolean[] {
  const has: boolean[] = Array(15).fill(false);
  for (const card of cards) has[value(card)] = true;
  return has;
}

// Hand type first, then up to 5 tie-breakers, packed into one number so ">" compares hands.
function packed(type: number, ...ties: number[]): number {
  let result = type;
  for (let i = 0; i < 5; i++) result = result * 15 + (ties[i] ?? 0);
  return result;
}
export const handType = (points: number) => Math.floor(points / 15 ** 5); // place in HAND_NAMES

// Score the best 5-card hand in 5 to 7 cards. Bigger wins, equal is a tie.
export function score(cards: string[]): number {
  const count: number[] = Array(15).fill(0);
  for (const card of cards) count[value(card)]++;

  let flush: number[] = [];
  for (const suit of SUITS) {
    const suited = cards.filter((card) => card[1] === suit);
    if (suited.length >= 5) {
      flush = suited.map(value).sort((a, b) => b - a);
      const high = straightHigh(valuesPresent(suited));
      if (high) return packed(8, high);
    }
  }

  // Different values, biggest group first, then highest value.
  const singles: number[] = [];
  for (let v = 14; v >= 2; v--) if (count[v]) singles.push(v);
  const [first, second] = [...singles].sort((a, b) => count[b] - count[a] || b - a);
  const rest = (...used: number[]) => singles.filter((v) => !used.includes(v));

  if (count[first] === 4) return packed(7, first, rest(first)[0]);
  if (count[first] === 3 && count[second] >= 2) return packed(6, first, second);
  if (flush.length) return packed(5, ...flush.slice(0, 5));
  const straight = straightHigh(count.map((n) => n > 0));
  if (straight) return packed(4, straight);
  if (count[first] === 3) return packed(3, first, ...rest(first).slice(0, 2));
  if (count[first] === 2 && count[second] === 2) {
    return packed(2, first, second, rest(first, second)[0]);
  }
  if (count[first] === 2) return packed(1, first, ...rest(first).slice(0, 3));
  return packed(0, ...singles.slice(0, 5));
}

// Average share of the pot I win against random hands if everyone stays to the end.
export function equity(mine: string[], board: string[] = [], opponents = 1, deals = 10_000,
  random = Math.random): number {
  const deck = DECK.filter((card) => !mine.includes(card) && !board.includes(card));
  const toCome = 5 - board.length;
  const needed = toCome + 2 * opponents;
  let total = 0;
  for (let deal = 0; deal < deals; deal++) {
    for (let i = 0; i < needed; i++) { // shuffle only the cards we need
      const j = i + Math.floor(random() * (deck.length - i));
      [deck[i], deck[j]] = [deck[j], deck[i]];
    }
    const fullBoard = [...board, ...deck.slice(0, toCome)];
    const myScore = score([...mine, ...fullBoard]);
    let share = 1;
    for (let i = toCome; i < needed && share > 0; i += 2) {
      const other = score([deck[i], deck[i + 1], ...fullBoard]);
      if (other > myScore) share = 0;
      else if (other === myScore) share++; // split with anyone who ties
    }
    if (share > 0) total += 1 / share;
  }
  return total / deals;
}

const straightOrFlush = (cards: string[]) =>
  [...SUITS].some((suit) => cards.filter((card) => card[1] === suit).length >= 5)
  || straightHigh(valuesPresent(cards)) > 0;

// At least 8 unseen cards give me a straight or flush that uses a card of mine.
export function strongDraw(mine: string[], board: string[]): boolean {
  if (handType(score([...mine, ...board])) >= 4) return false; // already a straight or better
  let helps = 0;
  for (const card of DECK) {
    if (mine.includes(card) || board.includes(card)) continue;
    const shared = [...board, card];
    const all = [...mine, ...shared];
    // If the board makes it alone, everyone has it, so mine has to be better.
    if (straightOrFlush(all) && (!straightOrFlush(shared) || score(all) > score(shared))) helps++;
  }
  return helps >= 8;
}

// Preflop: the starting hand, like "AKs". Later: chance of winning in tenths, "d" = strong draw.
export function group(mine: string[], board: string[] = [], random = Math.random): string {
  if (board.length === 0) {
    const [high, low] = [...mine].sort((a, b) => value(b) - value(a));
    return high[0] + low[0] + (high[0] === low[0] ? "" : high[1] === low[1] ? "s" : "o");
  }
  const tenth = Math.min(9, Math.floor(10 * equity(mine, board, 1, 10_000, random)));
  return tenth + (board.length < 5 && strongDraw(mine, board) ? "d" : "");
}
