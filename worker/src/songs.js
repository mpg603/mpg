// First Spin: keeps the three song lists up to date.
//
// Every 5 minutes it asks ListenBrainz for listens newer than the last one it saw, counts them against a private
// memory of every song heard before (rebuilt any time by uploading a Last.fm export at /seed), and adds a song to a list the moment it
// reaches its milestone:
//   discovered  = first ever play
//   returned    = second play, on a later day than the first
//   twelve      = twelfth play
// The memory lives in the Worker's private KV store as hashed fingerprints, never in the repo or on the website.
// The website only ever receives the 3 x 12 songs in "out".
//
// Secrets and bindings it needs: SONGS (KV namespace), LB_USER, SEED_TOKEN.
const N = 12;
const TZ = "America/New_York";
const SOURCE = "listenbrainz-3";                           // marks a history uploaded for this version
const MAX_PAGES = 4;                                       // 800 new listens per run is far more than 5 minutes needs
const MAX_COVERS = 8;                                      // cover lookups per run, to stay within Worker limits
const dayFmt = new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" });
const dayOf = (u) => dayFmt.format(new Date(u * 1000));
// How a song is recognised. The same code runs in the updater and in the upload page, so both file a play identically.
const ALIASES = [
  ["sean ono lennon", "sean lennon"],
  ["johnny clegg", "johnny clegg & savuka", "johnny clegg & juluka"],
  ["sunset rollercoaster", "落日飛車"], ["yuta orisaka", "orisaka yuta"], ["dingo", "dingo bells"],
  ["hall & oates", "daryl hall & john oates"],
  ["buddy holly", "buddy holly & the crickets"],
  ["elvis costello", "elvis costello & the attractions"],
  ["dave brubeck", "the dave brubeck quartet"], ["jakob ogawa", "jakob"],
  ["sammy rae", "sammy rae & the friends"],
];
const plain = (s) => String(s || "").normalize("NFKC").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").normalize("NFKC")
  .replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ").trim();
const ALIAS_MAP = new Map();
for (const g of ALIASES) for (const x of g) ALIAS_MAP.set(plain(x), plain(g[0]));
function canonArtist(s) {
  const a = plain(s).replace(/ and /g, " & ");
  return ALIAS_MAP.get(a) || a;
}
function canonTitle(s) {
  const t = plain(s).replace(/\[/g, "(").replace(/\]/g, ")")
    .replace(/\s*\((?:feat\.?|ft\.|featuring) [^)]*\)/g, "")
    .replace(/\s*-\s*(?:feat\.?|ft\.|featuring) .*$/, "")
    .replace(/\s*\([^)]*remaster[^)]*\)/g, "")
    .replace(/ - [^-]*remaster.*$/, "")
    .replace(/^(.+?) - (.+)$/, "$1 ($2)")
    .replace(/\s*\((?:acustic[ao]|acoustic)(?: version)?\)$/, "").trim();
  return t || plain(s);
}
const songKey = (artist, title) => canonArtist(artist) + "|" + canonTitle(title);

export async function fingerprint(salt, artist, title) {
  const bytes = new TextEncoder().encode(salt + "|" + songKey(artist, title));
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)).slice(0, 6);
  return [...digest].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function recentSince(env, cursor) {
  const out = [];
  let since = cursor;
  for (let page = 1; page <= MAX_PAGES; page++) {
    // with min_ts, ListenBrainz returns the oldest listens after that moment, so we walk forward in time
    const url = `https://api.listenbrainz.org/1/user/${encodeURIComponent(env.LB_USER)}/listens?min_ts=${since}&count=200`;
    const res = await fetch(url, { headers: { "User-Agent": "first-spin/2.0 (+https://miguelpg.org)" }, signal: AbortSignal.timeout(8000) });
    if (!res.ok) throw new Error("listenbrainz " + res.status);
    const listens = ((await res.json()).payload || {}).listens || [];
    let newest = since;
    for (const l of listens) {
      const m = l.track_metadata || {}, info = m.additional_info || {};
      const uts = Number(l.listened_at);
      if (!(uts > since) || !m.track_name || !m.artist_name) continue;
      newest = Math.max(newest, uts);
      // Last.fm usually kept only the first artist; ListenBrainz joins them all with commas
      const first = Array.isArray(info.artist_names) && info.artist_names[0];
      out.push({ uts, title: m.track_name, artist: first || m.artist_name, allArtists: m.artist_name, album: m.release_name || "", albumUrl: info.spotify_album_id });
    }
    if (newest === since) break;
    since = newest;
  }
  return out.sort((a, b) => a.uts - b.uts);
}

async function addCovers(items) {
  await Promise.all(items.slice(0, MAX_COVERS).map(async ({ item, albumUrl }) => {
    try {
      const res = await fetch("https://open.spotify.com/oembed?url=" + encodeURIComponent(albumUrl), { signal: AbortSignal.timeout(5000) });
      const art = res.ok && (await res.json()).thumbnail_url;
      if (art) item.art = art;
    } catch (e) { /* the song simply shows without a cover */ }
  }));
}

function tidy(out) {
  for (const k of ["discovered", "returned", "twelve"]) if (!Array.isArray(out[k])) out[k] = [];
  return out;
}

async function setStatus(env, obj) {
  try { await env.SONGS.put("status", JSON.stringify({ at: Math.floor(Date.now() / 1000), ...obj })); } catch (e) { /* the status page is a convenience only */ }
}

export async function updateSongs(env) {
  if (!env.SONGS) return { skipped: "no storage bound (SONGS)" };
  let result;
  try { result = await runUpdate(env); }
  catch (err) { await setStatus(env, { error: String(err).slice(0, 200) }); throw err; }
  await setStatus(env, result);
  return result;
}

async function runUpdate(env) {
  if (!env.LB_USER) return { skipped: "missing setting: LB_USER" };
  if ((await env.SONGS.get("source")) !== SOURCE) return { skipped: "not seeded for ListenBrainz yet" };
  const [cursorRaw, salt, outRaw] = await Promise.all([env.SONGS.get("cursor"), env.SONGS.get("salt"), env.SONGS.get("out")]);
  if (!cursorRaw || !salt || !outRaw) return { skipped: "not seeded yet" };
  const cursor = Number(cursorRaw);
  const out = tidy(JSON.parse(outRaw));

  const fresh = await recentSince(env, cursor);
  if (!fresh.length) return { added: 0 };

  const shards = new Map(), dirty = new Set();
  const load = async (name) => {
    if (!shards.has(name)) shards.set(name, (await env.SONGS.get("s:" + name, "json")) || {});
    return shards.get(name);
  };
  let newSongs = 0;
  const wantCovers = [];
  for (const t of fresh) {
    let h = await fingerprint(salt, t.artist, t.title);
    let shard = await load(h.slice(0, 2));
    if (!shard[h.slice(2)] && t.allArtists !== t.artist) { // an older play may be filed under all the artists
      const h2 = await fingerprint(salt, t.allArtists, t.title);
      const shard2 = await load(h2.slice(0, 2));
      if (shard2[h2.slice(2)]) { h = h2; shard = shard2; }
    }
    const id = h.slice(2);
    const e = shard[id] || [0, 0, 0, 0, 0]; // [plays, first, second, twelfth, last heard]
    if (e[4] && t.uts - e[4] < 60) continue; // the same song logged twice within a minute is one play
    e[4] = t.uts;
    e[0] += 1;
    let list = null;
    if (e[0] === 1) { e[1] = t.uts; list = "discovered"; newSongs++; }
    else if (e[0] === 2) { e[2] = t.uts; if (dayOf(t.uts) > dayOf(e[1])) list = "returned"; }
    else if (e[0] === 12) { e[3] = t.uts; list = "twelve"; }
    const kept = out.twelve.find((x) => songKey(x.artist, x.title) === songKey(t.artist, t.title));
    if (kept) { kept.plays = Math.max(kept.plays + 1, e[0]); if (list === "twelve") list = null; }
    shard[id] = e;
    dirty.add(h.slice(0, 2));
    if (list) {
      const item = { title: t.title, artist: t.artist, album: t.album, when: t.uts, plays: e[0] };
      if (t.albumUrl) wantCovers.push({ item, albumUrl: t.albumUrl });
      out[list] = [item, ...(out[list] || [])].slice(0, N);
    }
  }
  // newest first, and only for songs that are still on a list
  await addCovers(wantCovers.reverse().filter((w) => Object.values(out).some((v) => Array.isArray(v) && v.includes(w.item))));
  const last = fresh[fresh.length - 1].uts;
  out.totals = { ...(out.totals || {}), scrobbles: ((out.totals && out.totals.scrobbles) || 0) + fresh.length, songs: ((out.totals && out.totals.songs) || 0) + newSongs, to: last };

  // memory first, then the lists, then the bookmark: if anything fails midway the next run simply redoes it
  await Promise.all([...dirty].map((name) => env.SONGS.put("s:" + name, JSON.stringify(shards.get(name)))));
  await env.SONGS.put("out", JSON.stringify(out));
  await env.SONGS.put("cursor", String(last));
  return { added: fresh.length, newSongs };
}

// ---- web side ----
export async function statusResponse(env) {
  const raw = env.SONGS ? await env.SONGS.get("status") : null;
  const cursor = env.SONGS ? await env.SONGS.get("cursor") : null;
  const body = raw ? JSON.parse(raw) : { note: "The updater has not run yet (it runs every 5 minutes)." };
  if (body.at) body.ranAt = new Date(body.at * 1000).toISOString();
  if (cursor) body.lastScrobbleSeen = new Date(Number(cursor) * 1000).toISOString();
  body.version = "3.0"; body.hasStorage = !!env.SONGS; body.source = env.SONGS ? await env.SONGS.get("source") : null; body.hasUser = !!env.LB_USER; body.hasSeedToken = !!env.SEED_TOKEN;
  return new Response(JSON.stringify(body, null, 2), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
}

export async function songsResponse(env, json, request) {
  const raw = env.SONGS ? await env.SONGS.get("out") : null;
  if (!raw) return json(request, { ok: false, error: "not ready" }, 404, 0);
  return json(request, { ok: true, ...tidy(JSON.parse(raw)) }, 200, 60);
}

const SEED_PAGE = "<!doctype html><meta charset=\"utf-8\"><meta name=\"robots\" content=\"noindex\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>Update my music history</title><body style=\"font:17px/1.5 system-ui,sans-serif;max-width:520px;margin:70px auto;padding:0 16px;color:#222\">\n<h1 style=\"font-size:25px\">Update my music history</h1>\n<p>Choose your latest Last.fm export (.json). It replaces the base that First Spin counts from.</p>\n<p><label>Password (SEED_TOKEN)<br><input id=\"t\" type=\"password\" style=\"width:100%;padding:9px;box-sizing:border-box\"></label></p>\n<p><label>Last.fm export<br><input id=\"f\" type=\"file\" accept=\".json\" style=\"padding:9px 0\"></label></p>\n<p><button id=\"go\" style=\"padding:11px 24px;font-size:17px;border-radius:999px;border:0;background:#EFB9B2;cursor:pointer\">Upload</button></p>\n<p id=\"log\"></p>\n<script>// How a song is recognised. The same code runs in the updater and in the upload page, so both file a play identically.\nconst ALIASES = [\n  [\"sean ono lennon\", \"sean lennon\"],\n  [\"johnny clegg\", \"johnny clegg & savuka\", \"johnny clegg & juluka\"],\n  [\"sunset rollercoaster\", \"\u843d\u65e5\u98db\u8eca\"], [\"yuta orisaka\", \"orisaka yuta\"], [\"dingo\", \"dingo bells\"],\n  [\"hall & oates\", \"daryl hall & john oates\"],\n  [\"buddy holly\", \"buddy holly & the crickets\"],\n  [\"elvis costello\", \"elvis costello & the attractions\"],\n  [\"dave brubeck\", \"the dave brubeck quartet\"], [\"jakob ogawa\", \"jakob\"],\n  [\"sammy rae\", \"sammy rae & the friends\"],\n];\nconst plain = (s) => String(s || \"\").normalize(\"NFKC\").toLowerCase().normalize(\"NFD\").replace(/[\u0300-\u036f]/g, \"\").normalize(\"NFKC\")\n  .replace(/[\u2018\u2019]/g, \"'\").replace(/[\u201c\u201d]/g, '\"').replace(/\\s+/g, \" \").trim();\nconst ALIAS_MAP = new Map();\nfor (const g of ALIASES) for (const x of g) ALIAS_MAP.set(plain(x), plain(g[0]));\nfunction canonArtist(s) {\n  const a = plain(s).replace(/ and /g, \" & \");\n  return ALIAS_MAP.get(a) || a;\n}\nfunction canonTitle(s) {\n  const t = plain(s).replace(/\\[/g, \"(\").replace(/\\]/g, \")\")\n    .replace(/\\s*\\((?:feat\\.?|ft\\.|featuring) [^)]*\\)/g, \"\")\n    .replace(/\\s*-\\s*(?:feat\\.?|ft\\.|featuring) .*$/, \"\")\n    .replace(/\\s*\\([^)]*remaster[^)]*\\)/g, \"\")\n    .replace(/ - [^-]*remaster.*$/, \"\")\n    .replace(/^(.+?) - (.+)$/, \"$1 ($2)\")\n    .replace(/\\s*\\((?:acustic[ao]|acoustic)(?: version)?\\)$/, \"\").trim();\n  return t || plain(s);\n}\nconst songKey = (artist, title) => canonArtist(artist) + \"|\" + canonTitle(title);\n\nconst TZ = \"America/New_York\", SOURCE = \"listenbrainz-3\";\nconst $ = (id) => document.getElementById(id), log = (m) => { $(\"log\").textContent = m; };\nconst wait = (ms) => new Promise((r) => setTimeout(r, ms));\nasync function post(token, body) {\n  const r = await fetch(\"/seed\", { method: \"POST\", headers: { Authorization: \"Bearer \" + token, \"Content-Type\": \"application/json\" }, body: JSON.stringify(body) });\n  if (r.status === 401) throw new Error(\"wrong password\");\n  if (!r.ok) throw new Error(\"The Worker answered \" + r.status + \": \" + await r.text());\n}\nasync function build(data) {\n  if (!Array.isArray(data)) throw new Error(\"this doesn't look like a Last.fm scrobbles export\");\n  const plays = data.flatMap((pg) => (Array.isArray(pg) ? pg : pg && Array.isArray(pg.track) ? pg.track : [pg]))\n    .filter((x) => x && x.date && +x.date.uts > 0 && x.name && x.artist)\n    .map((x) => ({ artist: x.artist[\"#text\"] || x.artist.name || \"\", title: x.name, album: (x.album && x.album[\"#text\"]) || \"\", uts: +x.date.uts,\n      art: (((x.image || []).find((i) => i.size === \"extralarge\") || {})[\"#text\"]) || \"\" }))\n    .filter((x) => x.artist).sort((a, b) => a.uts - b.uts);\n  if (plays.length < 1000) throw new Error(\"only found \" + plays.length + \" plays in that file, so I stopped without changing anything\");\n  const fmt = new Intl.DateTimeFormat(\"en-CA\", { timeZone: TZ, year: \"numeric\", month: \"2-digit\", day: \"2-digit\" });\n  const day = (u) => fmt.format(new Date(u * 1000));\n  const songs = new Map(), lists = { discovered: [], returned: [], twelve: [] };\n  for (const p of plays) {\n    const k = songKey(p.artist, p.title);\n    let e = songs.get(k);\n    if (!e) songs.set(k, (e = [0, 0, 0, 0, 0]));\n    if (e[4] && p.uts - e[4] < 60) continue; // the same song logged twice within a minute is one play\n    e[4] = p.uts;\n    e[0]++;\n    let list = null;\n    if (e[0] === 1) { e[1] = p.uts; list = \"discovered\"; }\n    else if (e[0] === 2) { e[2] = p.uts; if (day(p.uts) > day(e[1])) list = \"returned\"; }\n    else if (e[0] === 12) { e[3] = p.uts; list = \"twelve\"; }\n    if (list) lists[list].push({ p, e });\n  }\n  const out = {};\n  for (const k in lists) out[k] = lists[k].slice(-12).reverse().map(({ p, e }) => {\n    const item = { title: p.title, artist: p.artist, album: p.album, when: p.uts, plays: e[0] };\n    if (/^https:/.test(p.art) && !p.art.includes(\"2a96cbd8b46e442fc41c2b86b821562f\")) item.art = p.art;\n    return item;\n  });\n  const first = plays[0].uts, last = plays[plays.length - 1].uts;\n  out.totals = { scrobbles: plays.length, songs: songs.size, from: first, to: last };\n  const salt = [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, \"0\")).join(\"\");\n  const shards = {};\n  for (let i = 0; i < 256; i++) shards[i.toString(16).padStart(2, \"0\")] = {};\n  const enc = new TextEncoder();\n  for (const [k, e] of songs) {\n    const d = new Uint8Array(await crypto.subtle.digest(\"SHA-256\", enc.encode(salt + \"|\" + k)));\n    const h = [...d.slice(0, 6)].map((b) => b.toString(16).padStart(2, \"0\")).join(\"\");\n    shards[h.slice(0, 2)][h.slice(2)] = e;\n  }\n  // a few minutes of margin, because ListenBrainz stamps the same play slightly later than Last.fm does\n  return { salt, out, shards, cursor: String(last + 240) };\n}\n$(\"go\").onclick = async () => {\n  const token = $(\"t\").value.trim(), file = $(\"f\").files[0];\n  if (!token || !file) { log(\"Enter the password and choose the file.\"); return; }\n  $(\"go\").disabled = true;\n  let paused = false;\n  try {\n    log(\"Reading your export\u2026\");\n    const seed = await build(JSON.parse(await file.text()));\n    log(\"Pausing the live updates\u2026\");\n    await post(token, { source: \"paused\" });\n    paused = true;\n    for (let s = 65; s > 0; s--) { log(\"Found \" + seed.out.totals.scrobbles.toLocaleString() + \" plays of \" + seed.out.totals.songs.toLocaleString() + \" songs. Starting upload in \" + s + \"s, keep this tab open.\"); await wait(1000); }\n    const names = Object.keys(seed.shards);\n    for (let i = 0; i < names.length; i += 30) {\n      const part = {};\n      names.slice(i, i + 30).forEach((n) => { part[n] = seed.shards[n]; });\n      await post(token, { shards: part });\n      log(\"Uploading\u2026 \" + Math.round(Math.min(i + 30, names.length) / names.length * 100) + \"%\");\n    }\n    await post(token, { salt: seed.salt, out: seed.out, cursor: seed.cursor });\n    await post(token, { source: SOURCE });\n    log(\"Done. Refresh your songs page in a minute.\");\n  } catch (e) {\n    log(\"Stopped: \" + e.message + (paused ? \"  Live updates are paused until an upload finishes, so just press Upload again.\" : \"\"));\n  }\n  $(\"go\").disabled = false;\n};\n</script></body>";

export async function seedHandler(request, env, json) {
  if (request.method === "GET") {
    return new Response(SEED_PAGE, { headers: { "Content-Type": "text/html; charset=utf-8", "X-Robots-Tag": "noindex", "Cache-Control": "no-store" } });
  }
  if (request.method !== "POST") return new Response("method", { status: 405 });
  const auth = request.headers.get("Authorization") || "";
  if (!env.SEED_TOKEN || auth !== "Bearer " + env.SEED_TOKEN) return new Response("unauthorized", { status: 401 });
  if (!env.SONGS) return new Response("no storage bound", { status: 500 });
  let body;
  try { body = await request.json(); } catch (e) { return new Response("bad json", { status: 400 }); }
  const names = Object.keys(body.shards || {});
  if (names.length > 40) return new Response("too many shards at once", { status: 400 });
  for (const n of names) if (!/^[0-9a-f]{2}$/.test(n)) return new Response("bad shard name", { status: 400 });
  await Promise.all(names.map((n) => env.SONGS.put("s:" + n, JSON.stringify(body.shards[n]))));
  if (body.salt) await env.SONGS.put("salt", String(body.salt));
  if (body.out) await env.SONGS.put("out", JSON.stringify(body.out));
  if (body.cursor) await env.SONGS.put("cursor", String(body.cursor));
  if (body.source) await env.SONGS.put("source", String(body.source)); // last, so updates only start once everything is in
  return new Response("ok", { status: 200 });
}
