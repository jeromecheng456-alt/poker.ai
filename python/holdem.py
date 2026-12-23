# No-limit hold'em betting for 2 to 6 players. Money is in whole cents.
# Moves: "f" = fold, "c" = check or call, "r" = bet or raise to a total for this round.

SMALL_BLIND = 50
BIG_BLIND = 100
BUY_IN = 5000
ROUNDS = ["preflop", "flop", "turn", "river"]


class Hand:
    """The betting in one hand. Players are seat numbers, going left around the table."""

    def __init__(self, stacks, dealer=0):
        assert 2 <= len(stacks) <= 6 and min(stacks) > 0
        self.n = len(stacks)
        self.dealer = dealer
        self.stacks = list(stacks)      # money each player has left
        self.paid = [0] * self.n        # put in during the whole hand
        self.folded = [False] * self.n
        self.finished = False
        self.round = 0
        self.start_round()

        # With 2 players the dealer posts the small blind.
        small = dealer if self.n == 2 else (dealer + 1) % self.n
        big = (small + 1) % self.n
        self.pay(small, SMALL_BLIND)
        self.pay(big, BIG_BLIND)
        self.high = BIG_BLIND
        self.next_turn(big)

    def start_round(self):
        self.bet = [0] * self.n         # put in during this round
        self.high = 0                   # the bet everyone has to match
        self.min_raise = BIG_BLIND      # smallest raise allowed
        self.acted = set()              # who has had a turn this round

    def pay(self, player, amount):
        amount = min(amount, self.stacks[player])  # not enough money = all-in
        self.stacks[player] -= amount
        self.bet[player] += amount
        self.paid[player] += amount

    def others(self, player):
        """Everyone else who has not folded."""
        return [p for p in range(self.n) if p != player and not self.folded[p]]

    def to_call(self, player):
        others = self.others(player)
        high = self.high
        if all(self.stacks[p] == 0 for p in others):
            # Only matters when the big blind is all-in for less than $1.
            high = max(self.bet[p] for p in others)
        return max(0, high - self.bet[player])

    def legal_moves(self):
        """Moves for the player whose turn it is."""
        player = self.turn
        owed = self.to_call(player)
        moves = ["f", "c"] if owed > 0 else ["c"]
        has_more = self.stacks[player] > owed
        rival_can_call = any(self.stacks[p] > 0 for p in self.others(player))
        # After your turn, only a full raise lets you raise again.
        reopened = player not in self.acted or owed >= self.min_raise
        if has_more and rival_can_call and reopened:
            moves.append("r")
        return moves

    def raise_range(self):
        """Smallest and biggest total to raise to. All-in is always allowed."""
        all_in = self.bet[self.turn] + self.stacks[self.turn]
        return min(self.high + self.min_raise, all_in), all_in

    def play(self, move, total=None):
        """Make a move. For "r", total is the new bet for this round, not the extra."""
        player = self.turn
        assert not self.finished and move in self.legal_moves(), move
        if move == "f":
            self.folded[player] = True
        elif move == "c":
            self.pay(player, self.to_call(player))
        else:
            smallest, biggest = self.raise_range()
            assert smallest <= total <= biggest, (smallest, total, biggest)
            self.min_raise = max(self.min_raise, total - self.high)
            self.high = total
            self.pay(player, total - self.bet[player])
        self.acted.add(player)
        self.next_turn(player)

    def next_turn(self, player):
        """Find who acts after this player, or move to the next round or the end."""
        self.turn = None
        left = [p for p in range(self.n) if not self.folded[p]]
        if len(left) == 1:
            self.finished = True
            return
        can_act = [p for p in left if self.stacks[p] > 0]
        for step in range(1, self.n + 1):
            p = (player + step) % self.n
            waiting = p not in self.acted and len(can_act) > 1
            if p in can_act and (self.to_call(p) > 0 or waiting):
                self.turn = p
                return
        if self.round == 3 or len(can_act) <= 1:  # nobody left to bet against
            self.finished = True
            return
        self.round += 1
        self.start_round()
        self.next_turn(self.dealer)  # first player left of the dealer

    def payout(self, scores):
        """Money each player gets back. scores[p] is the hand score, bigger wins."""
        won = [0] * self.n
        left = [p for p in range(self.n) if not self.folded[p]]
        left.sort(key=lambda p: (p - self.dealer - 1) % self.n)  # left of the dealer first
        floor = 0
        for top in sorted({self.paid[p] for p in left}):
            # One layer: what everyone, folded players too, put in between floor and top.
            pot = sum(max(0, min(paid, top) - floor) for paid in self.paid)
            can_win = [p for p in left if self.paid[p] >= top]
            if len(can_win) == 1:
                winners = can_win  # nobody to beat, so no score needed
            else:
                best = max(scores[p] for p in can_win)
                winners = [p for p in can_win if scores[p] == best]
            share, odd_cents = divmod(pot, len(winners))
            for p in winners:
                won[p] += share
            won[winners[0]] += odd_cents
            floor = top
        assert sum(won) == sum(self.paid)
        return won
