// Saves the newest Substack post as writing.json, in the same shape the Worker's /writing answers with.
// Tries the feed first, then Substack's post list, then the feed through a free public relay
// (Substack refuses GitHub's servers with a 403). Fails (and publishes nothing) if neither can be read.
import { readFileSync, writeFileSync } from "node:fs";

const HOME = "https://mpg603.substack.com";
const code = readFileSync(new URL("../worker/src/feed.js", import.meta.url));
const { parseFeed, toText } = await import("data:text/javascript;base64," + code.toString("base64"));

async function get(url, accept) {
  const res = await fetch(url, {
    headers: { "User-Agent": "Mozilla/5.0 (compatible; miguelpg-writing/1.0; +https://miguelpg.org)", Accept: accept },
    signal: AbortSignal.timeout(20000),
  });
  if (!res.ok) throw new Error(url + " answered " + res.status);
  return res;
}

async function fromFeed() {
  const res = await get(HOME + "/feed", "application/rss+xml, application/xml;q=0.9, */*;q=0.5");
  const p = parseFeed(await res.text());
  return { site: p.site, item: p.item };
}

async function fromRelay() {
  const res = await get("https://proxy.cors.dev/" + HOME + "/feed", "application/rss+xml, application/xml;q=0.9, */*;q=0.5");
  const p = parseFeed(await res.text());
  // only ever publish links that lead to this publication
  if (!p.item.link.startsWith(HOME + "/")) throw new Error("the relay sent an unexpected link");
  return { site: p.site, item: p.item };
}

async function fromArchive() {
  const res = await get(HOME + "/api/v1/archive?sort=new&limit=1", "application/json");
  const post = (await res.json())[0];
  if (!post || !post.title || !post.canonical_url || !post.post_date) throw new Error("post list looks wrong");
  return {
    site: { title: "A Word With You", link: HOME },
    item: {
      title: toText(post.title),
      link: post.canonical_url,
      date: new Date(post.post_date).toISOString(),
      subtitle: toText(post.subtitle || ""),
      excerpt: toText(post.truncated_body_text || ""),
      image: post.cover_image || "",
    },
  };
}

let found;
for (const way of [fromFeed, fromArchive, fromRelay]) {
  try { found = await way(); break; } catch (e) { console.log(way.name, "failed:", e.message); }
}
if (!found) { console.error("Substack could not be read; nothing was published."); process.exit(1); }

writeFileSync(process.argv[2], JSON.stringify({ ok: true, ...found }, null, 1) + "\n");
console.log("Newest post:", found.item.title, found.item.date);
