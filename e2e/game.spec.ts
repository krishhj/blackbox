import {
  test,
  expect,
  type Page,
  type Browser,
} from "../frontend/node_modules/@playwright/test/index.mjs";
import jsQR from "../frontend/node_modules/jsqr/dist/jsQR.js";
import { PNG } from "../frontend/node_modules/pngjs/lib/png.js";
const button = (p: Page, name: string) =>
  p.getByRole("button", { name, exact: true });
async function open(b: Browser, width = 1200) {
  const p = await b.newPage({ viewport: { width, height: 640 } });
  p.on("dialog", async (d) => await d.accept());
  p.on("pageerror", (e) => {
    throw e;
  });
  return p;
}
async function lobby(b: Browser, n: number, tournament = false) {
  const h = await open(b);
  await h.goto("/create");
  await h.getByLabel("Nickname").fill("Host");
  if (tournament) await h.getByLabel("Mode").selectOption("tournament");
  else await h.getByLabel("Rounds").selectOption("1");
  await button(h, "Create room").click();
  const code = await h.locator("h1").innerText();
  const png = PNG.sync.read(await h.locator(".sheet > svg").screenshot());
  const invite = jsQR(
    new Uint8ClampedArray(png.data),
    png.width,
    png.height,
  )?.data;
  expect(invite).toBe(new URL("/join/" + code, h.url()).href);
  const players = await Promise.all(
    Array.from({ length: n }, async (_, i) => {
      const p = await open(b, i === 0 ? 360 : 1200);
      await p.goto(i === 0 ? "/join" : i === 1 ? invite! : "/join/" + code);
      if (!i) await p.getByLabel("Room code").fill(code);
      await p.getByLabel("Nickname").fill("Player" + i);
      await button(p, "Join room").click();
      await button(p, "Ready").click();
      await expect(button(p, "Unready")).toBeVisible();
      return p;
    }),
  );
  if (!tournament) await button(h, "Ready").click();
  await button(h, "Start game").click();
  return { h, players };
}
async function vote(p: Page) {
  const tab = p.getByRole("button", { name: /Rules \(vote\)/ });
  if (await tab.isVisible()) await tab.click();
  await button(p, "Vote").first().click();
}
async function run(p: Page) {
  await button(p, "circle").click();
  await button(p, "diamond").click();
  await button(p, "Hold to run").click({ delay: 720 });
}
test("solo at phone widths", async ({ browser }) => {
  const p = await open(browser, 360);
  await p.goto("/");
  await button(p, "Try solo").click();
  await expect(p.getByRole("heading", { name: "Your clues" })).toBeVisible();
  for (const width of [360, 320]) {
    await p.setViewportSize({ width, height: 640 });
    expect(await p.evaluate(() => document.body.scrollWidth)).toBe(width);
    expect((await button(p, "Hold to run").boundingBox())!.y).toBeLessThan(590);
  }
  await run(p);
  await expect(p.getByText(/used a credit/)).toBeVisible();
  await vote(p);
  await button(p, "Next").click();
  await expect(p.getByText("Final score")).toBeVisible();
});
test("four casual contexts, shared experiment, refresh and replay", async ({
  browser,
}) => {
  const { h, players } = await lobby(browser, 3);
  const [p, q] = players;
  await expect(p.getByRole("heading", { name: "Your clues" })).toBeVisible();
  await run(p);
  for (const u of [h, ...players])
    await expect(u.getByText(/Player0 used a credit/)).toBeVisible();
  await button(q, "Share with team").click();
  await expect(p.getByText(/Player1 · Clue/)).toBeVisible();
  await vote(q);
  await q.reload();
  await expect(q.locator(".chip")).toHaveText("Player1");
  await vote(p);
  await vote(h);
  await button(h, "Next").click();
  await expect(q.getByText("Final score")).toBeVisible();
  await button(h, "Play again").click();
  await expect(button(p, "Ready")).toBeVisible();
});
test("eight players and projector host finish three rounds", async ({
  browser,
}) => {
  const { h, players } = await lobby(browser, 8, true);
  await expect(h.getByText("8 players · 2 teams")).toBeVisible();
  await button(h, "Start round").click();
  for (let i = 0; i < 3; i++) {
    await expect(
      players[0].getByRole("heading", { name: "Your clues" }),
    ).toBeVisible();
    const team = await Promise.all(
      players.map((p) => p.locator(".teamline").innerText()),
    );
    for (const name of ["Cipher", "Flux"]) {
      const group = players.filter((_, j) => team[j].startsWith(name));
      expect(group).toHaveLength(4);
      await Promise.all(group.slice(0, 3).map(vote));
      if (name === "Cipher")
        await expect(group[0].getByText(/Answer locked/)).toBeVisible();
    }
    await button(h, "Next").click();
  }
  await expect(h.getByText(/Winner/)).toBeVisible();
  await expect(players[0].locator(".podium b")).toHaveCount(2);
});
