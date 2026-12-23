// The Leduc page (leduc.html): table, buttons and chart.
import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/public-sans";
import "./style.css";
import {
  advance, botMove, chipsIn, facingRaise, inRound2, isBluff, isFinished, isYourTurn,
  legalMoves, newHand, RAISE_SIZES, yourWinnings, type Hand, type Move,
} from "./leduc";
import trained from "./leduc-policy.json"; // written by python/export_leduc.py

const byId = (id: string) => document.getElementById(`leduc-${id}`)!;
const button = (id: string) => byId(id) as HTMLButtonElement;
const BUTTONS: Record<string, Move> = { fold: "f", call: "c", raise: "r" };

let hand: Hand = newHand(0);
let score = 0;
let log: string[] = []; // what has happened this hand, in words

function showCard(id: string, owner: string, card: string, faceUp: boolean): void {
  const className = faceUp ? "card flip" : "card back";
  // Only touch the class when it changes, so the flip plays once.
  if (byId(id).className !== className) byId(id).className = className;
  byId(id).textContent = faceUp ? card : "?";
  byId(id).setAttribute("aria-label", `${owner}: ${faceUp ? card : "face down"}`);
}

// One sentence on how the hand ended.
function resultText(): string {
  const [yours, bots] = [hand.cards[hand.yourSeat], hand.cards[1 - hand.yourSeat]];
  const shared = hand.cards[2];
  const won = yourWinnings(hand);
  if (won === 0) return "Same card, so you split the pot.";
  const showdown = !hand.history.endsWith("f");
  const pair = showdown && yours === shared ? `You paired the ${shared}. `
    : showdown && bots === shared ? `The bot paired the ${shared}. ` : "";
  return `${pair}You ${won > 0 ? "win" : "lose"} ${Math.abs(won)}.`;
}

function show(): void {
  const { history, cards, yourSeat } = hand;
  const over = isFinished(history);
  const facing = facingRaise(history);
  const bluffed = isBluff(hand);
  showCard("your-card", "Your card", cards[yourSeat], true);
  showCard("bot-card", "Bot's card", cards[1 - yourSeat], over);
  showCard("shared-card", "Shared card", cards[2], inRound2(history));

  byId("bluff").hidden = !bluffed;
  document.getElementById("leduc")!.classList.toggle("is-bluff", bluffed);

  const raiseSize = RAISE_SIZES[inRound2(history) ? 1 : 0];
  byId("call").textContent = facing ? "Call" : "Check";
  byId("raise").textContent = `${facing ? "Raise" : "Bet"} ${raiseSize}`;
  const allowed = isYourTurn(hand) ? legalMoves(history) : [];
  for (const [id, move] of Object.entries(BUTTONS)) button(id).disabled = !allowed.includes(move);
  button("next").disabled = !over;

  const why = bluffed ? "In round 1 the bot raised with a J, the worst card." : "";
  byId("log").textContent = [...log, why, over ? resultText() : "Your turn."].filter(Boolean).join(" ");
  const [first, second] = chipsIn(history);
  byId("pot").textContent = String(first + second);
  byId("score").textContent = String(score);
}

function makeMove(who: "You" | "Bot", move: Move): void {
  const facing = facingRaise(hand.history);
  const word = { f: "fold", c: facing ? "call" : "check", r: facing ? "raise" : "bet" }[move];
  log.push(`${who} ${word}${who === "You" ? "" : "s"}.`);
  const wasRound1 = !inRound2(hand.history);
  hand.history = advance(hand.history, move);
  if (wasRound1 && inRound2(hand.history)) log = [`Shared card: ${hand.cards[2]}.`]; // keeps the text short
  if (isFinished(hand.history)) score += yourWinnings(hand);
}

function botTurns(): void {
  while (!isFinished(hand.history) && !isYourTurn(hand)) makeMove("Bot", botMove(trained.policy, hand));
  show();
}

function deal(yourSeat: number): void {
  hand = newHand(yourSeat);
  log = [yourSeat === 0 ? "You act first." : "Bot acts first."];
  botTurns();
}

for (const [id, move] of Object.entries(BUTTONS)) {
  byId(id).addEventListener("click", () => {
    if (!isYourTurn(hand)) return;
    makeMove("You", move);
    botTurns();
    // Keep keyboard players in place: the button they pressed may be gone.
    if (isFinished(hand.history)) byId("next").focus();
    else if (button(id).disabled) byId("call").focus();
  });
}
byId("next").addEventListener("click", () => {
  deal(1 - hand.yourSeat); // take turns going first
  if (isFinished(hand.history)) byId("next").focus();
  else byId("call").focus();
});

// How much a perfect opponent wins per hand, against training loops (log scale).
function chartSvg(points: { loops: number; exploitability: number }[]): string {
  const [width, height, left, right, pad] = [420, 220, 36, 44, 28];
  const lastLoops = points.at(-1)!.loops;
  const logRange = Math.log(lastLoops / points[0].loops);
  const x = (loops: number) => left + (Math.log(loops / points[0].loops) / logRange) * (width - left - right);
  const y = (chips: number) => height - pad - chips * (height - 2 * pad); // SVG y grows downward
  const grid = [0, 0.5, 1]
    .map((chips) =>
      `<line class="grid" x1="${left}" x2="${width - right}" y1="${y(chips)}" y2="${y(chips)}" />` +
      `<text x="${left - 6}" y="${y(chips) + 4}" text-anchor="end">${chips}</text>`)
    .join("");
  const ticks = [10, 100, 1000, 10000]
    .map((loops) => `<text x="${x(loops)}" y="${height - 8}" text-anchor="middle">${loops.toLocaleString()}</text>`)
    .join("");
  const line = points.map((p) => `${x(p.loops)},${y(p.exploitability)}`).join(" ");
  const ends = [points[0], points.at(-1)!]
    .map((p) => `<text class="k-label" x="${x(p.loops) + 12}" y="${y(p.exploitability) + 6}">${p.exploitability.toFixed(2)}</text>`)
    .join("");
  const label = `Chips a perfect opponent wins per hand, falling from ${points[0].exploitability.toFixed(2)} ` +
    `after ${points[0].loops} rounds of training to ${points.at(-1)!.exploitability.toFixed(2)} after ${lastLoops.toLocaleString()}.`;
  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${label}">` +
    `${grid}${ticks}<polyline class="k-line" points="${line}" />${ends}</svg>`;
}

byId("chart").innerHTML = chartSvg(trained.points);
deal(0);
