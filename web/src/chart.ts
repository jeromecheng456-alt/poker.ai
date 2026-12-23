// One snapshot of the opening bet rates after a number of hands (rates are 0 to 1).
export type Point = { hands: number; j: number; k: number };

const WIDTH = 420;
const HEIGHT = 260;
const LEFT = 36; // space for the % labels
const RIGHT = 76; // space for the line labels
const PAD = 24;

// Build the chart as SVG: a picture described by text, so no library is needed.
export function chartSvg(points: Point[]): string {
  const last = points.at(-1);
  const lastHands = last?.hands ?? 0;
  const x = (hands: number) => LEFT + (hands / lastHands) * (WIDTH - LEFT - RIGHT);
  const y = (rate: number) => HEIGHT - PAD - rate * (HEIGHT - 2 * PAD); // SVG y grows downward

  const line = (rate: (p: Point) => number, style: string) =>
    `<polyline class="${style}" points="${points.map((p) => `${x(p.hands)},${y(rate(p))}`).join(" ")}" />`;

  const grid = [0, 0.25, 0.5, 0.75, 1]
    .map(
      (rate) =>
        `<line class="grid" x1="${LEFT}" x2="${WIDTH - RIGHT}" y1="${y(rate)}" y2="${y(rate)}" />` +
        `<text x="${LEFT - 6}" y="${y(rate) + 4}" text-anchor="end">${rate * 100}%</text>`,
    )
    .join("");

  // names sit at the end of their own lines, so no separate legend is needed
  const labels = last
    ? `<text class="k-label" x="${x(lastHands) + 6}" y="${y(last.k) + 4}">bets K</text>` +
      `<text class="j-label" x="${x(lastHands) + 6}" y="${y(last.j) + 4}">bluffs J</text>`
    : "";

  return (
    `<svg viewBox="0 0 ${WIDTH} ${HEIGHT}" role="img" aria-label="Bet rate with K and with J over training. The J line settles at one third of the K line.">` +
    grid +
    line((p) => p.k, "k-line") +
    line((p) => p.j, "j-line") +
    line((p) => p.k / 3, "third-line") +
    labels +
    `<text x="${WIDTH - RIGHT}" y="${HEIGHT - 6}" text-anchor="end">${lastHands.toLocaleString()} hands</text>` +
    `</svg>`
  );
}
