// No-limit hold'em betting for 2 to 6 players, ported from python/holdem.py. Money is whole cents.
// Moves: "f" = fold, "c" = check or call, "r" = bet or raise to a total for this round.

export const SMALL_BLIND = 50;
export const BIG_BLIND = 100;
export const BUY_IN = 5000;
export type Move = "f" | "c" | "r";

export class Hand {
  n: number;
  dealer: number;
  stacks: number[]; // money each player has left
  paid: number[]; // put in during the whole hand
  folded: boolean[];
  finished = false;
  round = 0; // 0 = preflop, 3 = river
  turn = -1; // whose turn it is, -1 when finished
  bet: number[] = []; // put in during this round
  high = 0; // the bet everyone has to match
  minRaise = BIG_BLIND; // smallest raise allowed
  acted = new Set<number>(); // who has had a turn this round

  constructor(stacks: number[], dealer = 0) {
    this.n = stacks.length;
    this.dealer = dealer;
    this.stacks = [...stacks];
    this.paid = Array(this.n).fill(0);
    this.folded = Array(this.n).fill(false);
    this.startRound();
    // With 2 players the dealer posts the small blind.
    const small = this.n === 2 ? dealer : (dealer + 1) % this.n;
    const big = (small + 1) % this.n;
    this.pay(small, SMALL_BLIND);
    this.pay(big, BIG_BLIND);
    this.high = BIG_BLIND;
    this.nextTurn(big);
  }

  copy(): Hand {
    const other: Hand = Object.create(Hand.prototype);
    return Object.assign(other, this, {
      stacks: [...this.stacks], paid: [...this.paid], folded: [...this.folded],
      bet: [...this.bet], acted: new Set(this.acted),
    });
  }

  get pot(): number {
    return this.paid.reduce((a, b) => a + b, 0);
  }

  // Everyone who has not folded.
  get alive(): number[] {
    return this.folded.flatMap((folded, p) => (folded ? [] : [p]));
  }

  private startRound(): void {
    this.bet = Array(this.n).fill(0);
    this.high = 0;
    this.minRaise = BIG_BLIND;
    this.acted = new Set();
  }

  private pay(player: number, wanted: number): void {
    const amount = Math.min(wanted, this.stacks[player]); // not enough money = all-in
    this.stacks[player] -= amount;
    this.bet[player] += amount;
    this.paid[player] += amount;
  }

  others(player: number): number[] {
    return this.alive.filter((p) => p !== player);
  }

  toCall(player: number): number {
    const others = this.others(player);
    // The second case only matters when the big blind is all-in for less than $1.
    const high = others.some((p) => this.stacks[p] > 0)
      ? this.high : Math.max(...others.map((p) => this.bet[p]));
    return Math.max(0, high - this.bet[player]);
  }

  // Moves for the player whose turn it is.
  legalMoves(): Move[] {
    const player = this.turn;
    const owed = this.toCall(player);
    const moves: Move[] = owed > 0 ? ["f", "c"] : ["c"];
    const hasMore = this.stacks[player] > owed;
    const rivalCanCall = this.others(player).some((p) => this.stacks[p] > 0);
    // After your turn, only a full raise lets you raise again.
    const reopened = !this.acted.has(player) || owed >= this.minRaise;
    if (hasMore && rivalCanCall && reopened) moves.push("r");
    return moves;
  }

  // Smallest and biggest total to raise to. All-in is always allowed.
  raiseRange(): [number, number] {
    const allIn = this.bet[this.turn] + this.stacks[this.turn];
    return [Math.min(this.high + this.minRaise, allIn), allIn];
  }

  // Make a move. For "r", total is the new bet for this round, not the extra.
  play(move: Move, total = 0): void {
    const player = this.turn;
    if (this.finished || !this.legalMoves().includes(move)) throw new Error(`illegal move ${move}`);
    if (move === "f") {
      this.folded[player] = true;
    } else if (move === "c") {
      this.pay(player, this.toCall(player));
    } else {
      const [smallest, biggest] = this.raiseRange();
      if (!(total >= smallest && total <= biggest)) throw new Error(`illegal raise to ${total}`);
      this.minRaise = Math.max(this.minRaise, total - this.high);
      this.high = total;
      this.pay(player, total - this.bet[player]);
    }
    this.acted.add(player);
    this.nextTurn(player);
  }

  // Find who acts after this player, or move to the next round or the end.
  private nextTurn(player: number): void {
    this.turn = -1;
    const left = this.alive;
    if (left.length === 1) {
      this.finished = true;
      return;
    }
    const canAct = left.filter((p) => this.stacks[p] > 0);
    for (let step = 1; step <= this.n; step++) {
      const p = (player + step) % this.n;
      const waiting = !this.acted.has(p) && canAct.length > 1;
      if (canAct.includes(p) && (this.toCall(p) > 0 || waiting)) {
        this.turn = p;
        return;
      }
    }
    if (this.round === 3 || canAct.length <= 1) { // nobody left to bet against
      this.finished = true;
      return;
    }
    this.round++;
    this.startRound();
    this.nextTurn(this.dealer); // first player left of the dealer
  }

  // Money each player gets back. scores[p] is the hand score, bigger wins.
  payout(scores: number[]): number[] {
    const won: number[] = Array(this.n).fill(0);
    const seat = (p: number) => (p - this.dealer - 1 + this.n) % this.n; // left of the dealer first
    const left = this.alive.sort((a, b) => seat(a) - seat(b));
    let floor = 0;
    for (const top of [...new Set(left.map((p) => this.paid[p]))].sort((a, b) => a - b)) {
      // One layer: what everyone, folded players too, put in between floor and top.
      let pot = 0;
      for (const paid of this.paid) pot += Math.max(0, Math.min(paid, top) - floor);
      const canWin = left.filter((p) => this.paid[p] >= top);
      const best = Math.max(...canWin.map((p) => scores[p]));
      const winners = canWin.filter((p) => scores[p] === best);
      const share = Math.floor(pot / winners.length);
      for (const p of winners) won[p] += share;
      won[winners[0]] += pot % winners.length; // odd cents
      floor = top;
    }
    return won;
  }
}
