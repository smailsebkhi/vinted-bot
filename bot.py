import os, json, time, requests

WEBHOOK = os.environ["DISCORD_WEBHOOK"]
MAX_PRICE = 40
MAX_POSTS = 25
BASE = "https://www.vinted.fr"
API = "https://api.vinted.fr/svc-catalogue/items"
SEARCHES = [
    "nike running", "nike tech gris", "nike tech noir",
    "pull nike tech", "nike trail", "nike division",
    "nike aeroswift", "nike phenom", "nike kangourou",
    "nike therma-fit", "under armour hybrid",
    "under armour coldgear", "under armour unstoppable",
]
BAD = ["réplique", "replique", "copie", "fake", "faux", "imitation",
       "inspiré", "inspire", "contrefaçon", "lookalike", "dupe"]
SEEN_FILE = "seen.json"

seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
first_run = len(seen) == 0

s = requests.Session()
s.headers.update({
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                  "AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept-Language": "fr-FR,fr;q=0.9",
})
s.get(BASE, timeout=20)
cj = {c.name: c.value for c in s.cookies}
token, anon = cj.get("access_token_web"), cj.get("anon_id")
print("token", bool(token), "anon", bool(anon))

H = {"Accept": "application/json", "Origin": BASE,
     "Referer": BASE + "/", "Authorization": f"Bearer {token}"}
if anon:
    H["X-Anon-Id"] = anon

def fetch(q):
    base = {"search_text": q, "price_to": MAX_PRICE, "order": "newest_first"}
    for p in (base, {"search_text": q}):
        r = s.get(API, params=p, headers=H, timeout=20)
        if r.status_code in (401, 403):
            h2 = dict(H)
            h2["Cookie"] = "; ".join(f"{k}={v}" for k, v in cj.items())
            r = s.get(API, params=p, headers=h2, timeout=20)
        if r.status_code == 200:
            return r
        print(q, r.status_code, r.text[:150])
    return None

def price_of(it):
    p = it.get("price")
    if isinstance(p, dict):
        p = p.get("amount")
    try:
        return float(p)
    except Exception:
        return None

def photo_of(it):
    p = it.get("photo")
    if isinstance(p, dict) and p.get("url"):
        return p["url"]
    ph = it.get("photos")
    if isinstance(ph, list) and ph and isinstance(ph[0], dict):
        return ph[0].get("url")
    return None

posts = 0
for qi, q in enumerate(SEARCHES):
    try:
        r = fetch(q)
        if not r:
            continue
        data = r.json()
        items = data.get("items") or data.get("results") or []
        if qi == 0:
            print(q, len(items), list(data.keys()),
                  list(items[0].keys()) if items else "")
    except Exception as e:
        print(q, "erreur", e)
        continue
    for it in items:
        iid = str(it.get("id") or "")
        if not iid or iid in seen:
            continue
        seen.add(iid)
        if first_run or posts >= MAX_POSTS:
            continue
        title = it.get("title") or ""
        b = it.get("brand_title") or it.get("brand")
        if isinstance(b, dict):
            b = b.get("title") or b.get("name")
        b = b or "?"
        box = it.get("item_box") or {}
        if b == "?":
            b = box.get("first_line") or "?"
        size = it.get("size_title") or box.get("second_line") or "?"
        txt = (title + " " + b).lower()
        txt += " " + json.dumps(it.get("item_box"), ensure_ascii=False).lower()
        if not ("nike" in txt or "under armour" in txt or "underarmour" in txt):
            continue
        if any(w in txt for w in BAD):
            continue
        price = price_of(it)
        if price is not None and price > MAX_PRICE:
            continue
        u = it.get("url") or f"{BASE}/items/{iid}"
        if u.startswith("/"):
            u = BASE + u
        embed = {
            "title": title[:250] or "Annonce Vinted",
            "url": u,
            "description": f"💶 {price if price is not None else '?'} €\n"
                           f"📏 {size}\n🏷️ {b}\n🔎 {q}",
            "color": 0x09B1BA,
        }
        ph = photo_of(it)
        if ph:
            embed["thumbnail"] = {"url": ph}
        try:
            requests.post(WEBHOOK, json={"embeds": [embed]}, timeout=20)
            posts += 1
        except Exception as e:
            print("discord erreur", e)
        time.sleep(1)

print("annonces envoyées:", posts, "| premier passage:", first_run)
json.dump(list(seen)[-3000:], open(SEEN_FILE, "w"))
