import { betRate, trainDeal, type Table } from "./cfr";
import { chartSvg, type Point } from "./chart";
import { CARDS } from "./kuhn";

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

show();
train(100_000); // the bot trains as soon as the page opens
