import { betRate, trainDeal, type Table } from "./cfr";
import { chartSvg, type Point } from "./chart";
import { botMove, isBluff, isOver, isYourTurn, newHand, riggedBluff, yourWinnings, type Hand, type Move } from "./game";
import { CARDS } from "./kuhn";
import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/public-sans";
import "./style.css";

const SITUATIONS: Record<string, string> = {
  "": "acts first",
  p: "opponent passed",
  b: "opponent bet",
  pb: "passed, then opponent bet",
};
const BATCH = 2000; // hands per screen refresh, so the page does not freeze

let table: Table = {};
let count = 0;
let remaining = 0; // hands still to train
let points: Point[] = []; // chart history, one per batch

const byId = (id: string) => document.getElementById(id)!;

// Redraw the hand count and the 12-row table.
function show(): void {
  byId("count").textContent = count.toLocaleString();
  byId("chart").innerHTML = chartSvg(points);
  byId("spots").innerHTML = Object.entries(SITUATIONS)
    .flatMap(([history, label]) =>
      CARDS.map((card) => {
        const rate = betRate(table, card + history);
        const text = rate === null ? "not seen" : `${(rate * 100).toFixed(1)}%`;
        return `<tr><td>${card}</td><td>${label}</td><td>${text}</td></tr>`;
      }),
    )
    .join("");
}

// Train one batch, then redraw.
function step(): void {
  const size = Math.min(BATCH, remaining);
  for (let i = 0; i < size; i++) trainDeal(table);
  count += size;
  remaining -= size;
  const j = betRate(table, "J");
  const k = betRate(table, "K");
  if (j !== null && k !== null) points.push({ hands: count, j, k });
  show();
}

let running = false;

function train(hands: number): void {
  remaining += hands;
  if (!running) {
    running = true;
    requestAnimationFrame(loop);
  }
}

// Keeps exactly one training loop alive, even if Reset is pressed mid-run.
function loop(): void {
  if (remaining > 0) step();
  if (remaining > 0) requestAnimationFrame(loop);
  else running = false;
}

byId("train").addEventListener("click", () => train(100_000));
byId("reset").addEventListener("click", () => {
  table = {};
  count = 0;
  remaining = 0;
  points = [];
  show();
});

// --- Play against the bot ---

let hand: Hand = newHand(0);
let score = 0;
let rigged = false; // true while a staged bluff is on the table
let moves: string[] = []; // what has happened this hand, in words

function showGame(): void {
  const over = isOver(hand);
  const facingBet = hand.history.endsWith("b");
  const yourCard = hand.cards[hand.yourSeat];
  const botCard = over ? hand.cards[1 - hand.yourSeat] : "?";
  const bluffed = isBluff(hand);
  byId("your-card").textContent = yourCard;
  byId("your-card").setAttribute("aria-label", `Your card: ${yourCard}`);
  byId("bot-card").textContent = botCard;
  byId("bot-card").setAttribute("aria-label", over ? `Bot's card: ${botCard}` : "Bot's card, face down");
  byId("bot-card").className = over ? "card flip" : "card back";
  byId("table").classList.toggle("is-bluff", bluffed);
  byId("bluff").hidden = !bluffed;
  byId("pass").textContent = facingBet ? "Fold" : "Check";
  byId("bet").textContent = facingBet ? "Call" : "Bet";
  (byId("pass") as HTMLButtonElement).disabled = !isYourTurn(hand);
  (byId("bet") as HTMLButtonElement).disabled = !isYourTurn(hand);
  (byId("next") as HTMLButtonElement).disabled = !over;
  const won = over ? yourWinnings(hand) : 0;
  const result = over ? `You ${won > 0 ? "win" : "lose"} ${Math.abs(won)}.` : "Your turn.";
  const why = bluffed ? "It bet with a J, the worst card." : "";
  byId("log").textContent = [...moves, why, result].filter(Boolean).join(" ");
  byId("score").textContent = String(score);
}

function makeMove(who: string, move: Move): void {
  const facingBet = hand.history.endsWith("b");
  const word = move === "b" ? (facingBet ? "call" : "bet") : facingBet ? "fold" : "check";
  moves.push(`${who} ${word}${who === "You" ? "" : "s"}.`);
  hand.history += move;
  if (isOver(hand) && !rigged) score += yourWinnings(hand); // staged hands don't count
}

// Let the bot move until it is your turn or the hand ends.
function botTurns(): void {
  while (!isOver(hand) && !isYourTurn(hand)) makeMove("Bot", botMove(table, hand));
  showGame();
}

function dealBluff(): void {
  hand = riggedBluff();
  rigged = true;
  moves = ["Staged hand, not scored.", "Bot bets."];
  showGame();
  byId("bet").focus();
}

function deal(yourSeat: number): void {
  hand = newHand(yourSeat);
  rigged = false;
  moves = [yourSeat === 0 ? "You act first." : "Bot acts first."];
  botTurns();
}

function youPlay(move: Move): void {
  if (!isYourTurn(hand)) return;
  makeMove("You", move);
  botTurns();
  if (isOver(hand)) byId("next").focus(); // keep keyboard players in place
}

byId("pass").addEventListener("click", () => youPlay("p"));
byId("bet").addEventListener("click", () => youPlay("b"));
byId("next").addEventListener("click", () => deal(1 - hand.yourSeat)); // take turns going first
byId("rig").addEventListener("click", dealBluff);

show();
deal(0);
train(100_000); // the bot trains as soon as the page opens
