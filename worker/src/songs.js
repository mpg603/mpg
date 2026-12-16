// First Spin: keeps the three song lists up to date.
//
// Every 5 minutes it asks ListenBrainz for listens newer than the last one it saw, counts them against a private
// memory of every song heard before (built once from a Last.fm export), and adds a song to a list the moment it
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
const SOURCE = "listenbrainz";                             // marks a starting file made for this version
const MAX_PAGES = 4;                                       // 800 new listens per run is far more than 5 minutes needs
const MAX_COVERS = 8;                                      // cover lookups per run, to stay within Worker limits
const dayFmt = new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" });
const dayOf = (u) => dayFmt.format(new Date(u * 1000));
const norm = (s) => String(s || "").normalize("NFKC").replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').toLowerCase().replace(/\s+/g, " ").trim();
// Spotify and Last.fm label some songs differently: ignore "(feat. X)" and "remaster" notes when comparing.
const normTitle = (s) => norm(norm(s)
  .replace(/\s*[([](?:feat\.?|ft\.|featuring) [^)\]]*[)\]]/g, "")
  .replace(/\s*[([][^)\]]*remaster[^)\]]*[)\]]/g, "")
  .replace(/ - [^-]*remaster.*$/, "")) || norm(s);

export async function fingerprint(salt, artist, title) {
  const bytes = new TextEncoder().encode(salt + "|" + norm(artist) + "|" + normTitle(title));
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

// ---- "have I heard this before?" when the two services spell it differently ----
// Stored songs are one-way hashes, so instead of rewriting them we try the other likely spellings.
const ALIASES = [
  ["sean lennon", "sean ono lennon"],
  ["johnny clegg", "johnny clegg and savuka", "johnny clegg & savuka", "johnny clegg and juluka", "johnny clegg & juluka"],
  ["sunset rollercoaster", "落日飛車"], ["yuta orisaka", "orisaka yuta"], ["dingo", "dingo bells"],
  ["hall & oates", "daryl hall & john oates", "daryl hall and john oates"],
  ["buddy holly", "buddy holly & the crickets", "buddy holly and the crickets"],
  ["elvis costello", "elvis costello & the attractions", "elvis costello and the attractions"],
  ["dave brubeck", "the dave brubeck quartet"], ["jakob ogawa", "jakob"],
  ["sammy rae", "sammy rae & the friends", "sammy rae and the friends"],
];
const bare = (s) => norm(s).normalize("NFD").replace(/[̀-ͯ]/g, "").normalize("NFKC");
const ACCENTS = { a: "áàãâ", e: "éèê", i: "íï", o: "óòöõô", u: "úü", n: "ñ", c: "ç" };
function accented(s, max) {
  const out = [];
  for (let i = 0; i < s.length && out.length < max; i++) for (const x of ACCENTS[s[i]] || "") out.push(s.slice(0, i) + x + s.slice(i + 1));
  return out;
}
function artistSpellings(a) {
  const n = norm(a), b = bare(a), out = new Set([n, b]);
  for (const g of ALIASES) if (g.some((x) => bare(x) === b)) g.forEach((x) => { out.add(x); out.add(bare(x)); });
  for (const x of [...out]) { out.add(x.replace(/ & /g, " and ")); out.add(x.replace(/ and /g, " & ")); }
  return [...out];
}
function titleSpellings(t) {
  const n = normTitle(t), out = new Set([n, bare(n)]);
  let m = /^(.+?) - (.+)$/.exec(n);
  if (m) { out.add(`${m[1]} (${m[2]})`); out.add(`${m[1]} [${m[2]}]`); }
  m = /^(.+?) [([]([^()[\]]+)[)\]]$/.exec(n);
  if (m) { out.add(`${m[1]} - ${m[2]}`); out.add(`${m[1]} (${m[2]})`); out.add(`${m[1]} [${m[2]}]`); }
  return [...out];
}
export function spellings(artist, title) {
  const A = artistSpellings(artist), T = titleSpellings(title), seen = new Set(), out = [];
  const add = (a, t) => { const k = a + "|" + t; if (!seen.has(k) && out.length < 400) { seen.add(k); out.push([a, t]); } };
  for (const a of A) for (const t of T) add(a, t);
  const aa = accented(bare(artist), 40), tt = accented(bare(normTitle(title)), 40);
  for (const a of aa) for (const t of T) add(a, t);
  for (const t of tt) for (const a of A.slice(0, 3)) add(a, t);
  for (const a of aa.slice(0, 16)) for (const t of tt.slice(0, 12)) add(a, t);
  return out;
}

// Songs that were listed as first listens because of the old matching.
const NOT_NEW = [["fito paez", "11 y 6"], ["lluis llach", "l'estaca"], ["sean ono lennon", "parachute"]];
// Starting contents of "Keep coming back to", counted from the Dec 13 export. New songs are added as they hit 12.
const TWELVE_START = [{"title": "Natural", "artist": "Monsieur Periné", "album": "", "when": 1797094800, "plays": 12}, {"title": "Dinossauros", "artist": "Dingo", "album": "", "when": 1797094800, "plays": 13}, {"title": "Paper Planes", "artist": "M.I.A.", "album": "", "when": 1797008400, "plays": 12}, {"title": "Plasticities", "artist": "Andrew Bird", "album": "", "when": 1796835600, "plays": 12}, {"title": "Soledad y el Mar", "artist": "Natalia Lafourcade", "album": "", "when": 1796403600, "plays": 13}, {"title": "Barco a Venus", "artist": "Mecano", "album": "", "when": 1796230800, "plays": 25}, {"title": "La Chica Del Bikini Azul", "artist": "Luis Miguel", "album": "", "when": 1796144400, "plays": 12}, {"title": "Departamento", "artist": "Bandalos Chinos", "album": "", "when": 1796058000, "plays": 19}, {"title": "Anotop AT", "artist": "Feijoo Doble O", "album": "", "when": 1796058000, "plays": 40}, {"title": "Canadian Railroad Trilogy", "artist": "Gordon Lightfoot", "album": "", "when": 1795280400, "plays": 13}, {"title": "Es Por Ti", "artist": "Juanes", "album": "", "when": 1795280400, "plays": 12}, {"title": "New Zealand National Anthem", "artist": "Cindy Ruakere", "album": "", "when": 1795107600, "plays": 24}];
function tidy(out) {
  if (!Array.isArray(out.twelve)) out.twelve = TWELVE_START.map((x) => ({ ...x }));
  if (Array.isArray(out.discovered)) out.discovered = out.discovered.filter((x) => !NOT_NEW.some(([a, t]) => bare(x.artist) === a && bare(x.title).startsWith(t) && !/vivo|live/.test(bare(x.title))));
  return out;
}

// "Keep coming back to" from the data: walk back through the ListenBrainz history, add up each song's plays under
// all its spellings and band names, and keep the 12 songs whose combined 12th listen is most recent.
// One page per run; progress is kept in KV under "rebuild12". The current list stays up until the new one is complete.
const RB_PAGE = 150, RB_MAX_RUNS = 600;
const sameSong = (a, b) => bare(a.title) === bare(b.title) && bare(a.artist) === bare(b.artist);
async function rebuildTwelve(env) {
  const [salt, outRaw, cursorRaw, raw] = await Promise.all(["salt", "out", "cursor", "rebuild12"].map((k) => env.SONGS.get(k)));
  if (!salt || !outRaw || !cursorRaw) return;
  const cursor = Number(cursorRaw);
  const st = raw ? JSON.parse(raw) : { start: cursor, before: cursor + 1, top: cursor, seen: {}, rows: [], runs: 0 };
  if (st.done) return;
  const shards = new Map(), prints = new Map(), others = new Map();
  const entry = async (h) => {
    const name = h.slice(0, 2);
    if (!shards.has(name)) shards.set(name, (await env.SONGS.get("s:" + name, "json")) || {});
    return shards.get(name)[h.slice(2)];
  };
  const idOf = async (t) => {
    const k = t.artist + "\n" + t.allArtists + "\n" + t.title;
    if (prints.has(k)) return prints.get(k);
    let h = await fingerprint(salt, t.artist, t.title);
    if (!(await entry(h)) && t.allArtists !== t.artist) {
      const h2 = await fingerprint(salt, t.allArtists, t.title);
      if (await entry(h2)) h = h2;
    }
    prints.set(k, h);
    return h;
  };
  const otherNames = async (t, h) => { // where else this same song is counted
    if (others.has(h)) return others.get(h);
    const found = [], tried = new Set([h]);
    for (const [a, ti] of spellings(t.artist, t.title)) {
      const hx = await fingerprint(salt, a, ti);
      if (tried.has(hx)) continue;
      tried.add(hx);
      const o = await entry(hx);
      if (o) found.push([hx, o[0]]);
    }
    others.set(h, found);
    return found;
  };
  // plays since the search began are already in the totals
  if (cursor > st.top) {
    let newest = st.top;
    for (const t of await recentSince(env, st.top)) {
      if (t.uts > cursor) break;
      const h = await idOf(t);
      st.seen[h] = (st.seen[h] || 0) + 1;
      newest = t.uts;
    }
    st.top = newest;
    if (st.top < cursor) { await env.SONGS.put("rebuild12", JSON.stringify(st)); return; }
  }
  const url = `https://api.listenbrainz.org/1/user/${encodeURIComponent(env.LB_USER)}/listens?max_ts=${st.before}&count=${RB_PAGE}`;
  const res = await fetch(url, { headers: { "User-Agent": "first-spin/2.0 (+https://miguelpg.org)" }, signal: AbortSignal.timeout(8000) });
  if (!res.ok) throw new Error("listenbrainz " + res.status);
  const listens = (((await res.json()).payload || {}).listens || []).sort((a, b) => b.listened_at - a.listened_at);
  for (const l of listens) {
    if (st.rows.length >= N) break;
    const m = l.track_metadata || {}, info = m.additional_info || {}, uts = Number(l.listened_at);
    if (!(uts < st.before) || !m.track_name || !m.artist_name) continue;
    const first = Array.isArray(info.artist_names) && info.artist_names[0];
    const t = { uts, title: m.track_name, artist: first || m.artist_name, allArtists: m.artist_name, album: m.release_name || "" };
    const h = await idOf(t), e = await entry(h), later = st.seen[h] || 0;
    st.seen[h] = later + 1;
    if (!e) continue;
    const here = e[0] - later; // plays under this name, up to and including this listen
    if (here < 1 || here > 12) continue;
    let upTo = here, total = e[0];
    for (const [hx, plays] of await otherNames(t, h)) { upTo += Math.max(0, plays - (st.seen[hx] || 0)); total += plays; }
    if (upTo !== 12 || st.rows.some((x) => sameSong(x, t))) continue;
    st.rows.push({ title: t.title, artist: t.artist, album: t.album, when: uts, plays: total, albumUrl: info.spotify_album_id });
  }
  st.runs += 1;
  if (listens.length) st.before = Math.min(...listens.map((l) => Number(l.listened_at)));
  if (st.rows.length >= N) {
    const out = tidy(JSON.parse(outRaw));
    const list = out.twelve.filter((x) => x.when > st.start); // anything that hit 12 while this was running
    for (const r of st.rows) if (!list.some((x) => sameSong(x, r))) {
      const { albumUrl, ...item } = r;
      const old = out.twelve.find((x) => sameSong(x, r));
      list.push(old && old.art ? { ...item, art: old.art } : item);
    }
    out.twelve = list.sort((x, y) => y.when - x.when).slice(0, N);
    await addCovers(out.twelve.filter((x) => !x.art).map((item) => ({ item, albumUrl: (st.rows.find((r) => sameSong(r, item)) || {}).albumUrl })).filter((w) => w.albumUrl));
    await env.SONGS.put("out", JSON.stringify(out));
    st.done = "done"; st.seen = {}; st.rows = [];
  } else if (!listens.length || st.runs >= RB_MAX_RUNS) {
    st.done = `stopped at ${dayOf(st.before)} with ${st.rows.length} of 12 songs found, list left as it was`; st.seen = {}; st.rows = [];
  }
  await env.SONGS.put("rebuild12", JSON.stringify(st));
}

async function setStatus(env, obj) {
  try { await env.SONGS.put("status", JSON.stringify({ at: Math.floor(Date.now() / 1000), ...obj })); } catch (e) { /* the status page is a convenience only */ }
}

export async function updateSongs(env) {
  if (!env.SONGS) return { skipped: "no storage bound (SONGS)" };
  let result;
  try { result = await runUpdate(env); }
  catch (err) { await setStatus(env, { error: String(err).slice(0, 200) }); throw err; }
  if (!result.skipped && !result.added) {
    try { await rebuildTwelve(env); } catch (err) { result.rebuildError = String(err).slice(0, 200); }
  }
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
    // One song can be filed under several spellings or band names (Dingo Bells / Dingo). Below 12 plays, look for all
    // of them and add them together first, so a milestone only fires on the real combined count.
    if (!shard[h.slice(2)] || shard[h.slice(2)][0] < 12) {
      for (const [a, ti] of spellings(t.artist, t.title)) {
        const bytes = new TextEncoder().encode(salt + "|" + a + "|" + ti);
        const hx = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)).slice(0, 6)].map((b) => b.toString(16).padStart(2, "0")).join("");
        if (hx === h) continue;
        const sh = await load(hx.slice(0, 2)), other = sh[hx.slice(2)];
        if (!other) continue;
        const mine = shard[h.slice(2)];
        if (!mine) { h = hx; shard = sh; continue; }
        const firsts = [mine[1], other[1]].sort((x, y) => x - y);
        const seconds = [mine[2], other[2], firsts[1]].filter(Boolean).sort((x, y) => x - y);
        shard[h.slice(2)] = [mine[0] + other[0], firsts[0], seconds[0] || 0, mine[3] || other[3]];
        delete sh[hx.slice(2)];
        dirty.add(h.slice(0, 2)); dirty.add(hx.slice(0, 2));
      }
    }
    const id = h.slice(2);
    const e = shard[id] || [0, 0, 0, 0]; // [plays, first, second, tenth]
    e[0] += 1;
    let list = null;
    if (e[0] === 1) { e[1] = t.uts; list = "discovered"; newSongs++; }
    else if (e[0] === 2) { e[2] = t.uts; if (dayOf(t.uts) > dayOf(e[1])) list = "returned"; }
    else if (e[0] === 12) { e[3] = t.uts; list = "twelve"; }
    const kept = out.twelve.find((x) => bare(x.title) === bare(t.title) && bare(x.artist) === bare(t.artist));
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
  const rb = env.SONGS ? await env.SONGS.get("rebuild12", "json") : null;
  if (rb) body.keepComingBackTo = rb.done || `rebuilding: ${rb.rows.length} of 12 found, checked back to ${dayOf(rb.before)}`;
  body.version = "2.6"; body.hasStorage = !!env.SONGS; body.source = env.SONGS ? await env.SONGS.get("source") : null; body.hasUser = !!env.LB_USER; body.hasSeedToken = !!env.SEED_TOKEN;
  return new Response(JSON.stringify(body, null, 2), { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
}

export async function songsResponse(env, json, request) {
  const raw = env.SONGS ? await env.SONGS.get("out") : null;
  if (!raw) return json(request, { ok: false, error: "not ready" }, 404, 0);
  return json(request, { ok: true, ...tidy(JSON.parse(raw)) }, 200, 60);
}

// /songs-rebuild: the same rebuild as the timer does, but run step after step from an open page.
// It can only advance that one job, and does nothing once the job is finished.
const REBUILD_PAGE = `<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Keep coming back to</title>
<body style="font:18px/1.5 system-ui,sans-serif;max-width:520px;margin:80px auto;padding:0 16px;text-align:center;color:#222">
<h1 style="font-size:26px">Keep coming back to</h1>
<button id="go" style="padding:12px 26px;font-size:18px;border-radius:999px;border:0;background:#EFB9B2;cursor:pointer">Count my songs</button>
<p id="msg"></p>
<script>
const go=document.getElementById('go'),msg=document.getElementById('msg'),wait=ms=>new Promise(r=>setTimeout(r,ms));
go.onclick=async()=>{
  go.disabled=true;go.style.opacity=.5;msg.textContent='Starting… keep this tab open.';
  let bad=0;
  while(true){
    try{
      const r=await fetch(location.pathname,{method:'POST'}),b=await r.json();
      if(b.error)throw new Error(b.error);
      bad=0;
      if(b.done==='done'){msg.textContent='Done. Refresh your songs page in a minute.';return}
      if(b.done){msg.textContent=b.done;return}
      msg.textContent=b.found+' of 12 found, checked back to '+b.back;
    }catch(e){
      if(++bad>=6){msg.textContent='It hit an error: '+e.message;go.disabled=false;go.style.opacity=1;return}
      await wait(5000);
    }
    await wait(1500);
  }
};
</script></body>`;

export async function rebuildResponse(request, env) {
  if (request.method === "GET") return new Response(REBUILD_PAGE, { headers: { "Content-Type": "text/html; charset=utf-8", "X-Robots-Tag": "noindex", "Cache-Control": "no-store" } });
  if (request.method !== "POST") return new Response("method", { status: 405 });
  const reply = (b) => new Response(JSON.stringify(b), { headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
  if (!env.SONGS || !env.LB_USER || (await env.SONGS.get("source")) !== SOURCE) return reply({ error: "the updater is not set up" });
  try { await rebuildTwelve(env); } catch (err) { return reply({ error: String(err).slice(0, 200) }); }
  const st = await env.SONGS.get("rebuild12", "json");
  if (!st) return reply({ error: "no song history stored" });
  return reply(st.done ? { done: st.done } : { found: st.rows.length, back: dayOf(st.before) });
}

const SEED_PAGE = `<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>First Spin setup</title><body style="font:16px/1.5 system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 16px">
<h1>First Spin setup</h1>
<p>One-time upload of the private starting file. It goes only to this Worker.</p>
<p><label>Password (SEED_TOKEN)<br><input id="t" type="password" style="width:100%;padding:8px"></label></p>
<p><label>Seed file<br><input id="f" type="file" accept=".json"></label></p>
<p><button id="go" style="padding:10px 18px;font-size:16px">Upload</button></p>
<pre id="log" style="white-space:pre-wrap"></pre>
<script>
const log=m=>document.getElementById('log').textContent=m;
async function post(token,body){
  const r=await fetch('/seed',{method:'POST',headers:{'Authorization':'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!r.ok)throw new Error('The Worker answered '+r.status+': '+await r.text());
}
document.getElementById('go').onclick=async()=>{
  try{
    const token=document.getElementById('t').value.trim(),file=document.getElementById('f').files[0];
    if(!token||!file){log('Enter the password and choose the file.');return}
    log('Reading the file…');
    const seed=JSON.parse(await file.text()),names=Object.keys(seed.shards);
    for(let i=0;i<names.length;i+=30){
      const part={};names.slice(i,i+30).forEach(n=>part[n]=seed.shards[n]);
      await post(token,{shards:part});log('Uploaded '+Math.min(i+30,names.length)+' of '+names.length+'…');
    }
    await post(token,{salt:seed.salt,out:seed.out,cursor:seed.cursor,source:seed.source});
    log('Done. The song lists will update on their own from now on. You can close this page.');
  }catch(e){log('Something went wrong: '+e.message)}
};
</script></body>`;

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
