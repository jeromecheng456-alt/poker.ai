// The trained 6-player bot, read from the file that python/export6.py writes.
import { RANKS } from "./holdem-cards";
import { walk, type Node, type Tree } from "./tree6";

export type Practice = "never" | "little" | "enough";
export type Bot = (node: Node, group: string) => { practice: Practice; chances: number[] };

const LEVELS: Practice[] = ["never", "little", "enough"];
const strongFirst = [...RANKS].reverse();
const PREFLOP = strongFirst.flatMap((high, i) => strongFirst.slice(i).flatMap((low) =>
  (high === low ? [""] : ["s", "o"]).map((kind) => high + low + kind)));
const TENTHS = [..."0123456789"];
const LATER = [...TENTHS, ...TENTHS.map((tenth) => tenth + "d")];

// All hand groups at this point, in the order of the file. No draws are left on the river.
export const groupsFor = (node: Node) =>
  node.round === 0 ? PREFLOP : node.round === 3 ? TENTHS : LATER;

// data: one byte of practice per spot, then one byte per move (chance x 255).
export function readBot(tree: Tree, data: Uint8Array): Bot {
  const places = new Map<Node, { spot: number; move: number }>(); // where each node starts
  let spots = 0;
  let moves = 0;
  for (const game of [tree.root, ...tree.flops]) {
    for (const node of walk(game)) {
      if (node.finished) continue;
      places.set(node, { spot: spots, move: moves });
      spots += groupsFor(node).length;
      moves += groupsFor(node).length * node.moves.length;
    }
  }
  if (spots + moves !== data.length) throw new Error("the strategy file does not fit the betting lines");

  return (node, group) => {
    const place = places.get(node);
    const index = groupsFor(node).indexOf(group);
    if (!place || index < 0) throw new Error(`no spot for ${node.name} ${group}`);
    const start = spots + place.move + index * node.moves.length;
    return {
      practice: LEVELS[data[place.spot + index]],
      chances: [...data.subarray(start, start + node.moves.length)].map((byte) => byte / 255),
    };
  };
}

export async function unzip(zipped: Blob): Promise<Uint8Array> {
  const stream = zipped.stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}
