// The advisor page (advisor.html): type in what happens at the table, get the bot's move.
// Everything entered in this hand is one list, so undo removes the last entry.
import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/public-sans";
import "./style.css";
import "./advisor.css";
import { advise, BOARD_CARDS, replay, type Action, type Advice, type Option } from "./advice";
import { readBot, unzip, type Bot } from "./bot6";
import { RANKS } from "./holdem-cards";
import type { Hand } from "./holdem";
import { buildTree } from "./tree6";

type Entry = { card: string } | { action: Action };
type Game = { players: number; me: number; log: Entry[] }; // me: 0 = dealer, then going left

const SUIT_SIGNS: Record<string, string> = { s: "♠\uFE0E", h: "♥\uFE0E", d: "♦\uFE0E", c: "♣\uFE0E" };
const SUIT_NAMES: Record<string, string> = { s: "spades", h: "hearts", d: "diamonds", c: "clubs" };
const STREETS = ["preflop", "flop", "turn", "river"];
const SAVED = "advisor-hand"; // so a locked phone does not lose the hand

const byId = (id: string) => document.getElementById(id)!;
const money = (cents: number) => `$${(cents / 100).toFixed(cents % 100 ? 2 : 0)}`;
const percent = (share: number) => `${Math.round(share * 100)}%`;
const seatNames = (players: number) =>
  players === 2 ? ["Dealer", "Big blind"]
    : ["Dealer", "Small blind", "Big blind", "Seat 4", "Seat 5", "Seat 6"].slice(0, players);

const tree = buildTree();
let bot: Bot | null = null;
let botError = false;
let game = load();
let before: Game | null = null; // the previous hand, so undo also takes back "Next hand"
let rank = ""; // first half of a card that is being picked
let raising = false; // the raise amounts are open
let typed = ""; // amount typed by hand
let error = "";
let known: { key: string; advice: Advice } | null = null; // so opening a menu does not recalculate

function load(): Game {
  const fresh: Game = { players: 6, me: 0, log: [] };
  try {
    const saved: Game | null = JSON.parse(localStorage.getItem(SAVED) ?? "null");
    if (!saved) return fresh;
    replay(tree, saved.players, split(saved).actions); // throws when it makes no sense
    return saved;
  } catch {
    return fresh;
  }
}

function save(): void {
  try {
    localStorage.setItem(SAVED, JSON.stringify(game));
  } catch { /* private mode: the page still works, it just forgets */ }
}

function split({ log }: Game): { mine: string[]; board: string[]; actions: Action[] } {
  const cards = log.flatMap((entry) => ("card" in entry ? [entry.card] : []));
  const actions = log.flatMap((entry) => ("action" in entry ? [entry.action] : []));
  return { mine: cards.slice(0, 2), board: cards.slice(2), actions };
}

// Why there is nothing left to decide, or "".
function overText(hand: Hand): string {
  if (hand.folded[game.me]) return "You folded.";
  if (hand.finished) return hand.alive.length === 1 ? "Everyone else folded. You win." : "No more betting. Show the cards.";
  if (hand.stacks[game.me] === 0) return "You are all-in. Nothing more to decide.";
  return "";
}

// --- What each part of the page shows ---

const cardFace = (card: string, kind: string) => card
  ? `<div class="card ${kind} ${"hd".includes(card[1]) ? "red" : ""}" role="img" aria-label="${card[0]} of ${SUIT_NAMES[card[1]]}">${card[0]}${SUIT_SIGNS[card[1]]}</div>`
  : `<div class="card empty ${kind}"></div>`;

function seatsHtml(hand: Hand, over: boolean): string {
  return seatNames(game.players).map((name, seat) => {
    const short = { Dealer: "D", "Small blind": "SB", "Big blind": "BB" }[name] ?? name.slice(5);
    const mine = seat === game.me;
    const status = hand.folded[seat] ? "fold" : hand.stacks[seat] === 0 ? "all-in"
      : hand.bet[seat] ? money(hand.bet[seat]) : "–";
    const turn = !over && hand.turn === seat;
    return `<li class="${mine ? "me" : ""} ${turn ? "turn" : ""} ${hand.folded[seat] ? "out" : ""}"` +
      `${turn ? ' aria-current="true"' : ""}><strong>${mine ? "You" : short}</strong><span>${status}</span></li>`;
  }).join("");
}

const button = (action: string, text: string, more = "") => `<button data-do="${action}" ${more}>${text}</button>`;
const choice = (action: string, text: string, on: boolean) => button(action, text, `class="pick" aria-pressed="${on}"`);

function setupHtml(): string {
  const players = [2, 3, 4, 5, 6].map((n) => choice(`players ${n}`, String(n), n === game.players)).join("");
  const seats = seatNames(game.players).map((name, seat) => {
    const short = { Dealer: "Dealer", "Small blind": "SB", "Big blind": "BB" }[name] ?? name.slice(5);
    return choice(`me ${seat}`, short, seat === game.me);
  }).join("");
  return `<p class="setup">Players</p><div class="row">${players}</div>` +
    `<p class="setup">Your seat, going left from the dealer</p><div class="row">${seats}</div>`;
}

function pickerHtml(title: string, used: string[]): string {
  const ranks = [...RANKS].reverse().map((r) => {
    const gone = Object.keys(SUIT_SIGNS).every((suit) => used.includes(r + suit));
    return button(`rank ${r}`, r, `class="pick" aria-pressed="${r === rank}" ${gone ? "disabled" : ""}`);
  }).join("");
  const suits = Object.entries(SUIT_SIGNS).map(([suit, sign]) =>
    button(`suit ${suit}`, sign, `class="pick suit ${"hd".includes(suit) ? "red" : ""}" aria-label="${SUIT_NAMES[suit]}"` +
      `${!rank || used.includes(rank + suit) ? " disabled" : ""}`)).join("");
  return `<h2>${title}</h2><div class="ranks">${ranks}</div><div class="row">${suits}</div>`;
}

// Likely raise totals, so most raises are one tap.
function quickTotals(hand: Hand): number[] {
  const pot = hand.pot + hand.toCall(hand.turn);
  const totals = hand.round === 0 && hand.high <= 100 ? [200, 300, 350, 400, 500, 600, 800, 1000]
    : hand.high ? [2, 2.5, 3, 4].map((times) => times * hand.high)
      : [0.25, 0.5, 0.75, 1].map((share) => share * pot);
  const smallest = hand.raiseRange()[0];
  const wanted = hand.turn === game.me
    ? known?.advice.options.flatMap((option) => option.total ?? []) ?? [] : [];
  const rounded = [...wanted, ...totals].map((total) => Math.round(total / 50) * 50);
  return [...new Set(rounded)].filter((total) => total >= smallest).sort((a, b) => a - b).slice(0, 8);
}

function actionsHtml(hand: Hand): string {
  const mine = hand.turn === game.me;
  const owed = hand.toCall(hand.turn);
  const title = mine ? "What did you do?" : `${seatNames(game.players)[hand.turn]}?`;
  if (raising) {
    const canRaise = hand.legalMoves().includes("r");
    const quick = canRaise ? quickTotals(hand).map((total) => button(`raise ${total}`, money(total))).join("") : "";
    return `<h2>${title} ${hand.high ? "Raise to" : "Bet"}</h2><div class="amounts">${quick}</div>` +
      `<label>Other amount, total for this round ($)<input id="amount" inputmode="decimal" autocomplete="off" value="${typed.replace(/[^\d.,$ ]/g, "")}" /></label>` +
      `<div class="row">${canRaise ? button("typed r", hand.high ? "Raise" : "Bet") : ""}${button("typed a", "All-in")}${button("back", "Back", 'class="quiet"')}</div>`;
  }
  const foldAll = !mine && owed && !hand.folded[game.me] ? `<div class="row">${button("fold-to-me", "All fold to you", 'class="quiet"')}</div>` : "";
  return `<h2>${title}</h2><div class="row">` +
    (owed ? button("fold", "Fold") : "") +
    button("call", owed ? `Call ${money(owed)}` : "Check") +
    button("open-raise", hand.high ? "Raise" : "Bet") + `</div>${foldAll}`;
}

const optionText = (option: Option, toCall: number): string =>
  option.move === "f" ? "Fold" : option.move === "a" ? "All-in"
    : option.move === "c" ? (toCall ? `Call ${money(toCall)}` : "Check")
      : `${toCall ? "Raise to" : "Bet"} ${money(option.total!)}`;

function adviceHtml(advice: Advice, hand: Hand): string {
  const { options, practice, why, oddSize, winning, toCall, price } = advice;
  // Before the flop the big blind can check, but a raise is still "raise to".
  const words = (option: Option) => option.move === "r" && hand.high
    ? `Raise to ${money(option.total!)}` : optionText(option, toCall);
  const odds = `<p>You win about <strong>${percent(winning)}</strong> against random hands.` +
    (toCall ? ` Calling ${money(toCall)} needs <strong>${percent(price)}</strong>.` : "") + `</p>`;
  if (!options.length) return `<h2>No bot move</h2><p>${why}</p>${odds}`;
  const bars = options.map((option) =>
    `<li><span>${words(option)}</span><i style="width:${option.chance * 100}%"></i><b>${percent(option.chance)}</b></li>`).join("");
  const marks = [practice === "little" && "Little practice: the bot rarely saw this spot.",
    oddSize && "Odd bet size: the bot learned a quite different price."].filter(Boolean)
    .map((text) => `<p class="mark">${text}</p>`).join("");
  return `<h2>${words(options[0])}</h2><ul class="bars">${bars}</ul>${marks}${odds}`;
}

function show(): void {
  const { mine, board, actions } = split(game);
  const { hand } = replay(tree, game.players, actions);
  const over = overText(hand);
  const boardNeeded = BOARD_CARDS[hand.round];
  const needCards = mine.length < 2 || (!over && board.length < boardNeeded);
  const myTurn = !needCards && !over && hand.turn === game.me;

  byId("seats").innerHTML = seatsHtml(hand, over !== "");
  byId("cards").innerHTML = [0, 1].map((i) => cardFace(mine[i] ?? "", "mine")).join("") +
    [0, 1, 2, 3, 4].map((i) => cardFace(board[i] ?? "", "shared")).join("");
  byId("pot").textContent = money(hand.pot);
  (byId("undo") as HTMLButtonElement).disabled = game.log.length === 0 && !rank && !before;

  const key = JSON.stringify(game);
  let advice = "";
  if (myTurn && known?.key === key) advice = adviceHtml(known.advice, hand);
  else if (myTurn && botError) advice = `<h2>Bot did not load</h2><p>Check the connection.</p>${button("reload", "Try again")}`;
  else if (myTurn) {
    advice = "<h2>Thinking…</h2>";
    if (bot) setTimeout(think, 20, key); // lets the page draw first
  }
  if (byId("advice").innerHTML !== advice) byId("advice").innerHTML = advice;

  let controls: string;
  if (needCards) {
    const title = mine.length < 2 ? `Your ${mine.length ? "second" : "first"} card`
      : boardNeeded === 3 ? `Flop, card ${board.length + 1} of 3` : `The ${STREETS[hand.round]} card`;
    controls = (game.log.length ? "" : setupHtml()) + pickerHtml(title, [...mine, ...board]);
  } else if (over) {
    controls = `<h2>${over}</h2><div class="row">${button("next", "Next hand")}</div>`;
  } else {
    controls = actionsHtml(hand);
  }
  const hadFocus = byId("controls").contains(document.activeElement);
  byId("controls").innerHTML = controls + (error ? `<p class="error" role="alert">${error}</p>` : "");
  if (hadFocus) byId("controls").querySelector<HTMLElement>("button:not(:disabled)")?.focus({ preventScroll: true });
}

function think(key: string): void {
  if (!bot || known?.key === key || key !== JSON.stringify(game)) return; // something was entered meanwhile
  known = { key, advice: advise(tree, bot, { players: game.players, me: game.me, ...split(game) }) };
  show();
}

// --- What the buttons do ---

function add(entry: Entry): void {
  const next = { ...game, log: [...game.log, entry] };
  replay(tree, next.players, split(next).actions); // throws if the move is not allowed
  game = next;
  raising = false;
  typed = rank = "";
}

function foldToMe(): void {
  for (;;) {
    const { hand } = replay(tree, game.players, split(game).actions);
    if (hand.finished || hand.turn === game.me || !hand.toCall(hand.turn)) return;
    add({ action: { move: "f" } });
  }
}

function addTyped(move: "r" | "a"): void {
  const cleaned = typed.trim().replace("$", "").replace(",", ".");
  const total = Math.round(Number(cleaned) * 100);
  const { hand } = replay(tree, game.players, split(game).actions);
  const smallest = hand.raiseRange()[0];
  if (!cleaned || !Number.isFinite(total)) error = "Type an amount first.";
  else if (total <= hand.bet[hand.turn]) error = `They already have ${money(hand.bet[hand.turn])} in.`;
  else if (move === "r" && total < smallest) error = `The smallest is ${money(smallest)}. For less, use All-in.`;
  else if (total > 100_000) error = "That is more than $1,000. Check the amount.";
  else if (total > hand.high && !hand.legalMoves().includes("r")) error = "Nobody can raise here, only call.";
  else add({ action: { move, total } });
}

function nextHand(): void {
  before = game;
  // The dealer button moves one seat to the left, so I get one seat closer to it.
  game = { players: game.players, me: (game.me + game.players - 1) % game.players, log: [] };
  raising = false;
  typed = rank = "";
}

function undo(): void {
  if (raising) raising = false;
  else if (rank) rank = "";
  else if (game.log.length) game = { ...game, log: game.log.slice(0, -1) };
  else if (before) [game, before] = [before, null];
  typed = "";
}

function act(action: string): void {
  const [what, value] = action.split(" ");
  error = "";
  if (what === "players") game = { ...game, players: Number(value), me: Math.min(game.me, Number(value) - 1) };
  else if (what === "me") game = { ...game, me: Number(value) };
  else if (what === "rank") rank = value;
  else if (what === "suit") add({ card: rank + value });
  else if (what === "fold") add({ action: { move: "f" } });
  else if (what === "call") add({ action: { move: "c" } });
  else if (what === "raise") add({ action: { move: "r", total: Number(value) } });
  else if (what === "typed") addTyped(value as "r" | "a");
  else if (what === "fold-to-me") foldToMe();
  else if (what === "open-raise") raising = true;
  else if (what === "back") raising = false;
  else if (what === "next") nextHand();
  else if (what === "undo") undo();
  else if (what === "reload") void loadBot();
  save();
  show();
}

document.addEventListener("click", (event) => {
  const target = (event.target as HTMLElement).closest<HTMLElement>("[data-do]");
  if (target) act(target.dataset.do!);
});
document.addEventListener("input", (event) => {
  if ((event.target as HTMLElement).id === "amount") typed = (event.target as HTMLInputElement).value;
});
byId("undo").dataset.do = "undo";
byId("next").dataset.do = "next";

async function loadBot(): Promise<void> {
  botError = false;
  try {
    const response = await fetch("/bot6.bin");
    if (!response.ok) throw new Error(String(response.status));
    bot = readBot(tree, await unzip(await response.blob()));
  } catch {
    botError = true;
  }
  show();
}

show();
void loadBot();
