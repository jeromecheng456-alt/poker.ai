// The six-player page (holdem.html): you against five copies of the trained bot.
import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/public-sans";
import "./style.css";
import "./holdem.css";
import { readBot, unzip, type Bot } from "./bot6";
import { HAND_NAMES, handType, score } from "./holdem-cards";
import { BIG_BLIND, SMALL_BLIND } from "./holdem";
import { boardShown, deal, isMyTurn, isOver, options, play, playBot, PLAYERS, result, type Game } from "./table6";
import { buildTree, type Letter } from "./tree6";

const byId = (id: string) => document.getElementById(`holdem-${id}`)!;
const button = (id: string) => byId(id) as HTMLButtonElement;
const BUTTONS: Record<string, Letter[]> = { fold: ["f"], call: ["c"], small: ["p", "q"], big: ["h"], allin: ["a"] };
const SUIT: Record<string, [string, string]> = {
  s: ["♠", "spades"], h: ["♥", "hearts"], d: ["♦", "diamonds"], c: ["♣", "clubs"],
};
const RANK_NAMES: Record<string, string> = { T: "10", J: "jack", Q: "queen", K: "king", A: "ace" };
const ROUND_NAMES = ["before the flop", "on the flop", "on the turn", "on the river"];
const BOT_PAUSE = 750; // time to read each bot's move
const FOLDED_PAUSE = 300; // quicker once you are out

const tree = buildTree();
let bot: Bot;
let game: Game;
let said: string[] = []; // the last move of each seat this round, in words
let winnings = 0; // cents, over all hands
let hands = 0;
let settled = false; // this hand is already in the winnings
let timer = 0;

const money = (cents: number) => `$${cents % 100 ? (cents / 100).toFixed(2) : cents / 100}`;
const signed = (cents: number) => (cents > 0 ? "+" : cents < 0 ? "-" : "") + money(Math.abs(cents));
// Bot 1 sits on your left and acts right after you, Bot 5 is on your right.
const seatOf = (place: number) => (game.me + place) % PLAYERS;
const nameOf = (player: number) =>
  player === game.me ? "You" : `Bot ${(player - game.me + PLAYERS) % PLAYERS}`;

function cardHtml(card: string | null, extra = ""): string {
  if (!card) return `<span class="card back ${extra}" role="img" aria-label="face down"></span>`;
  const [sign, suit] = SUIT[card[1]];
  const rank = card[0] === "T" ? "10" : card[0];
  return `<span class="card ${"hd".includes(card[1]) ? "red" : ""} ${extra}" role="img" ` +
    `aria-label="${RANK_NAMES[card[0]] ?? card[0]} of ${suit}">${rank}<i>${sign}</i></span>`;
}

// Only touch the page when something changed, so a card flips once.
function fill(element: HTMLElement, html: string): void {
  if (element.dataset.html === html) return;
  element.dataset.html = html;
  element.innerHTML = html;
}

function drawBots(over: boolean, won: number[]): void {
  const seats = Array.from({ length: PLAYERS - 1 }, (_, i) => seatOf(i + 1));
  fill(byId("bots"), seats.map((p) => {
    const classes = [
      game.hand.folded[p] ? "folded" : "",
      !over && game.hand.turn === p ? "thinking" : "",
      won[p] > 0 ? "winner" : "",
    ].join(" ");
    const dealer = p === 0 ? `<b class="dealer" title="Dealer" aria-label="dealer">D</b>` : "";
    const cards = game.cards[p].map((card) => cardHtml(over ? card : null, over ? "flip" : "")).join("");
    return `<li class="${classes}"><span class="name">${nameOf(p)}${dealer}</span>` +
      `<span class="hole">${cards}</span><span class="said">${said[p] ?? ""}</span></li>`;
  }).join(""));
}

function drawButtons(): void {
  const allowed = isMyTurn(game) ? options(game) : [];
  const { hand } = game;
  const verb = hand.high > 0 ? "Raise to" : "Bet";
  for (const [id, letters] of Object.entries(BUTTONS)) {
    const option = allowed.find((o) => letters.includes(o.letter));
    button(id).disabled = !option;
    if (!option || id === "fold") continue;
    const owed = hand.toCall(game.me);
    button(id).textContent = id === "call" ? (owed ? `Call ${money(Math.min(owed, hand.stacks[game.me]))}` : "Check")
      : id === "allin" ? `All-in ${money(option.total)}` : `${verb} ${money(option.total)}`;
  }
  // Once you have folded there is no need to watch the rest.
  button("next").disabled = !(isOver(game) || hand.folded[game.me]);
}

function draw(log: string): void {
  const over = isOver(game);
  const board = boardShown(game);
  drawBots(over, over ? result(game).won : []);
  [...byId("board").children].forEach((slot, i) => fill(slot as HTMLElement,
    board[i] ? cardHtml(board[i], "flip") : `<span class="card empty" aria-hidden="true"></span>`));
  fill(byId("yours"), game.cards[game.me].map((card) => cardHtml(card, "flip")).join(""));
  byId("yours").classList.toggle("folded", game.hand.folded[game.me]);

  const best = board.length ? HAND_NAMES[handType(score([...game.cards[game.me], ...board]))] : "";
  byId("you").innerHTML = `You${game.me === 0 ? `<b class="dealer" title="Dealer" aria-label="dealer">D</b>` : ""}` +
    (best ? ` &middot; ${best}` : "");
  byId("pot").textContent = money(game.hand.pot);
  byId("score").textContent = `${signed(winnings)} after ${hands} ${hands === 1 ? "hand" : "hands"}`;

  const bluffed = over && !!game.weakBet;
  byId("bluff").hidden = !bluffed;
  document.getElementById("holdem")!.classList.toggle("is-bluff", bluffed);
  byId("log").textContent = log;
  drawButtons();
}

// Add this hand to the winnings, once.
function settle(profit: number): void {
  if (settled) return;
  settled = true;
  winnings += profit;
  hands++;
}

const withArticle = (hand: string) => (/^(two|three|four)/.test(hand) ? hand : `a ${hand}`);

// One or two sentences on how the hand ended.
function endText(): string {
  const { hand, weakBet, me } = game;
  const { won, scores } = result(game);
  const alive = hand.alive;
  const winners = alive.filter((p) => won[p] > 0);
  const best = Math.max(...alive.map((p) => scores[p]));
  const top = winners.filter((p) => scores[p] === best);
  const names = top.map(nameOf).join(" and ").replace("and You", "and you");
  const verb = top.length > 1 ? "split the pot" : top[0] === me ? "win" : "wins";
  const text = alive.length === 1
    ? `Everyone else folded, so ${alive[0] === me ? "you win" : `${nameOf(alive[0])} wins`} the pot.`
    : `${names} ${verb} with ${withArticle(HAND_NAMES[handType(best)])}.`;
  const profit = won[me] - hand.paid[me];
  const mine = profit > 0 ? `You are up ${money(profit)}.` : profit < 0 ? `You lose ${money(-profit)}.` : "You break even.";
  const bluff = weakBet ? `${nameOf(weakBet.player)} bet ${ROUND_NAMES[weakBet.round]} with a weak hand. ` : "";
  return `${bluff}${text} ${mine}`;
}

function makeMove(letter: Letter | null): string {
  const player = game.hand.turn;
  const owed = game.hand.toCall(player);
  const canPay = game.hand.stacks[player];
  const before = game.hand.high;
  const round = game.node.round;
  const allowed = options(game);
  const move = letter ?? playBot(game, bot);
  if (letter) play(game, letter);

  const total = allowed.find((o) => o.letter === move)!.total;
  const short = move === "f" ? "Fold" : move === "c" ? (owed ? `Call ${money(Math.min(owed, canPay))}` : "Check")
    : move === "a" ? `All-in ${money(total)}` : `${before ? "Raise" : "Bet"} ${money(total)}`;
  if (!isOver(game) && game.node.round > round) said = said.map((_, p) => (game.hand.folded[p] ? "Fold" : ""));
  else said[player] = short;

  const you = player === game.me;
  const words = move === "f" ? (you ? "fold" : "folds")
    : move === "c" ? (owed ? `${you ? "call" : "calls"} ${money(Math.min(owed, canPay))}` : you ? "check" : "checks")
    : move === "a" ? `${you ? "go" : "goes"} all-in`
    : `${before ? (you ? "raise to" : "raises to") : you ? "bet" : "bets"} ${money(total)}`;
  return `${nameOf(player)} ${words}.`;
}

// Show the table, then let the next bot move after a short pause.
function carryOn(log: string, focus = false): void {
  const { hand, me } = game;
  if (isOver(game)) {
    settle(result(game).won[me] - hand.paid[me]);
    draw(endText());
  } else if (isMyTurn(game)) {
    const owed = hand.toCall(me);
    draw(`${log} Your turn${owed ? `, ${money(Math.min(owed, hand.stacks[me]))} to call` : ""}.`.trim());
  } else {
    if (hand.folded[me]) settle(-hand.paid[me]);
    draw(log);
    timer = window.setTimeout(() => carryOn(makeMove(null), focus), hand.folded[me] ? FOLDED_PAUSE : BOT_PAUSE);
    return;
  }
  // Keep keyboard players in place: the button they pressed is gone.
  const lost = document.activeElement === document.body || (document.activeElement as HTMLButtonElement).disabled;
  if (focus && lost) button(isOver(game) ? "next" : "call").focus({ preventScroll: true });
}

function newHand(me: number, focus = false): void {
  window.clearTimeout(timer);
  game = deal(tree, me);
  settled = false;
  said = Array(PLAYERS).fill("");
  said[1] = `Blind ${money(SMALL_BLIND)}`;
  said[2] = `Blind ${money(BIG_BLIND)}`;
  carryOn("New hand.", focus);
}

for (const [id, letters] of Object.entries(BUTTONS)) {
  byId(id).addEventListener("click", () => {
    const option = isMyTurn(game) && options(game).find((o) => letters.includes(o.letter));
    if (option) carryOn(makeMove(option.letter), true);
  });
}
// The dealer button moves one seat to the left, so you move one seat back.
byId("next").addEventListener("click", () => newHand((game.me + PLAYERS - 1) % PLAYERS, true));

try {
  const response = await fetch("/bot6.bin");
  if (!response.ok) throw new Error(`status ${response.status}`);
  bot = readBot(tree, await unzip(await response.blob()));
  newHand(0);
} catch (error) {
  console.error(error);
  byId("log").textContent = "The bots did not load. Check your connection and reload the page.";
}
