import json, os, time, urllib.error, urllib.request

def get(url, headers={}):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)

universe = os.environ.get("UNIVERSE_ID") or "10775506388"
def entry(store, key):
    return get(f"https://apis.roblox.com/cloud/v2/universes/{universe}/data-stores/{store}/entries/{key}",
               {"x-api-key": os.environ["ROBLOX_KEY"]})["value"]

site = entry("SiteData", "Data")          # written by the game on server start
try:
    exist = entry("UnitExist_v2", "Counts")
except urllib.error.HTTPError as e:
    if e.code != 404: raise
    exist = {}

TILE, GEM = 85782125289499, 133158568307711
want = {u["image"] for u in site["units"] if u.get("image")} | {TILE, GEM}
img = {}
for attempt in range(5):                  # thumbnails can be "Pending" at first
    left = list(want - set(img))
    if not left: break
    for i in range(0, len(left), 100):    # the API takes at most 100 ids at once
        ids = ",".join(map(str, left[i:i+100]))
        for t in get(f"https://thumbnails.roblox.com/v1/assets?assetIds={ids}&size=420x420&format=Png")["data"]:
            if t["state"] == "Completed": img[t["targetId"]] = t["imageUrl"]
    time.sleep(3)

units = []
for u in site["units"]:
    total, rows = 0, []
    for i, l in enumerate(u["levels"], 1):
        total += l["Cost"]
        dps = l["Damage"] / l["Cooldown"] + l.get("BurnDPS", 0)
        rows.append({"Lv": i, "Damage": l["Damage"], "DPS": round(dps, 1), "Range": l["Range"],
                     "Cooldown": l["Cooldown"], "Cost": l["Cost"], "Total": total,
                     **{k: v for k, v in l.items() if k in ("Coins", "BurnDPS", "Blast", "DamageBuff", "SlowPercent")}})
    units.append({"name": u["name"], "rarity": u["rarity"], "exist": int(exist.get(u["key"], 0)),
                  "img": img.get(u.get("image")), "value": u.get("value"), "trend": u.get("trend"),
                  "note": u.get("note"), "dps": rows[-1]["DPS"], "lv": rows})
json.dump({"tile": img.get(TILE), "gemIcon": img.get(GEM), "gems": site.get("gems"),
           "units": units, "log": site["log"]}, open("site/data.json", "w"))
