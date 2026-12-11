import os, json, time, requests

WEBHOOK = os.environ["DISCORD_WEBHOOK"]
MAX_PRICE = 40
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

first_run = not os.path.exists(SEEN_FILE)
seen = set(json.load(open(SEEN_FILE))) if not first_run else set()

s = requests.Session()
s.headers.update({
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                  "AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept": "application/json",
    "Accept-Language": "fr-FR,fr;q=0.9",
})
s.get("https://www.vinted.fr", timeout=20)  # récupère les cookies 
print("home", s.get("https://www.vinted.fr", timeout=20).status_code, list(s.cookies.keys()))

def price_of(it):
    p = it.get("price")
    return float(p["amount"] if isinstance(p, dict) else p)

for q in SEARCHES:
    try:
        r = s.get("https://www.vinted.fr/api/v2/catalog/items", params={
            "search_text": q, "price_to": MAX_PRICE,
            "order": "newest_first", "per_page": 20}, timeout=20)
        print(q, r.status_code, r.text[:150]); items = r.json().get("items", [])
    except Exception as e:
        print(q, "erreur", e)
        continue
    for it in items:
        iid = it["id"]
        if iid in seen:
            continue
        seen.add(iid)
        if first_run:
            continue
        title = it.get("title", "")
        brand = (it.get("brand_title") or "").lower()
        if brand and not ("nike" in brand or "under armour" in brand):
            continue
        if any(b in title.lower() for b in BAD):
            continue
        price = price_of(it)
        if price > MAX_PRICE:
            continue
        embed = {
            "title": title[:250],
            "url": it["url"],
            "description": f"💶 {price:.2f} €\n📏 {it.get('size_title','?')}\n🏷️ {it.get('brand_title','?')}\n🔎 {q}",
            "color": 0x09B1BA,
        }
        photo = it.get("photo") or {}
        if photo.get("url"):
            embed["thumbnail"] = {"url": photo["url"]}
        requests.post(WEBHOOK, json={"embeds": [embed]}, timeout=20)
        time.sleep(1)

json.dump(list(seen)[-3000:], open(SEEN_FILE, "w"))
