// One snapshot of the opening bet rates after a number of hands (rates are 0 to 1).
export type Point = { hands: number; j: number; k: number };

const WIDTH = 600;
const HEIGHT = 300;
const PAD = 40; // space for the axis labels

// Build the chart as SVG: a picture described by text, so no library is needed.
export function chartSvg(points: Point[]): string {
  const lastHands = points.at(-1)?.hands ?? 0;
  const x = (hands: number) => PAD + (hands / lastHands) * (WIDTH - 2 * PAD);
  const y = (rate: number) => HEIGHT - PAD - rate * (HEIGHT - 2 * PAD); // SVG y grows downward

  const line = (rate: (p: Point) => number, color: string, dash = "") => {
    const coords = points.map((p) => `${x(p.hands)},${y(rate(p))}`).join(" ");
    return `<polyline points="${coords}" fill="none" stroke="${color}" stroke-width="2" stroke-dasharray="${dash}" />`;
  };

  const grid = [0, 0.25, 0.5, 0.75, 1]
    .map(
      (rate) =>
        `<line x1="${PAD}" x2="${WIDTH - PAD}" y1="${y(rate)}" y2="${y(rate)}" stroke="#ddd" />` +
        `<text x="${PAD - 6}" y="${y(rate) + 4}" text-anchor="end" font-size="12">${rate * 100}%</text>`,
    )
    .join("");

  return (
    `<svg viewBox="0 0 ${WIDTH} ${HEIGHT}" width="100%" style="max-width:${WIDTH}px">` +
    grid +
    line((p) => p.k, "#1f6feb") +
    line((p) => p.j, "#d1242f") +
    line((p) => p.k / 3, "#d1242f", "6 4") +
    `<text x="${WIDTH - PAD}" y="${HEIGHT - 12}" text-anchor="end" font-size="12">${lastHands.toLocaleString()} hands</text>` +
    `</svg>`
  );
}
