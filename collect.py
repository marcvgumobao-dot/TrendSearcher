import os, re, sqlite3, yaml
import datetime as dt
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ---------- CHUNK 1: setup ----------
yt = build("youtube", "v3", developerKey=os.environ["YT_API_KEY"])
db = sqlite3.connect("clips.db")
db.executescript(open("schema.sql", encoding="utf-8").read())
cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))

utc_now = dt.datetime.now(dt.timezone.utc)
now = utc_now.strftime("%Y-%m-%dT%H:%M:%S")
since = (utc_now - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")

# ---------- CHUNK 2: helper ----------
def iso_to_sec(d):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d)
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s

# ---------- CHUNK 3: find videos, then save them ----------
for niche, n in cfg["niches"].items():
    ids = set()

    # 3a: keyword search (skipped when the list is empty)
    for kw in n.get("keywords", []):
        r = yt.search().list(q=kw, part="id", type="video", order="viewCount",
                             publishedAfter=since, maxResults=25,
                             relevanceLanguage="en").execute()
        ids |= {i["id"]["videoId"] for i in r["items"]}

    # 3b: watch specific channels
    for handle in n.get("channels", []):
        ch = yt.channels().list(part="contentDetails", forHandle=handle).execute().get("items", [])
        if not ch:
            print("  handle not found:", handle)
            continue
        uploads = ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        try:
            pl = yt.playlistItems().list(part="contentDetails", playlistId=uploads,
                                         maxResults=15).execute()
        except HttpError:
            print("  could not read uploads for:", handle)
            continue
        recent = [it["contentDetails"]["videoId"] for it in pl["items"]
                  if it["contentDetails"].get("videoPublishedAt", "") >= since]
        print("  ", handle, "->", len(recent), "new videos")
        ids.update(recent)

    ids = list(ids)
    print(niche, ": found", len(ids), "videos")

    # 3c: get details for every video found and save them
    for i in range(0, len(ids), 50):
        batch = ids[i:i + 50]
        vids = yt.videos().list(part="snippet,statistics,contentDetails",
                                id=",".join(batch)).execute()["items"]
        chan_ids = list({v["snippet"]["channelId"] for v in vids})
        chans = yt.channels().list(part="statistics", id=",".join(chan_ids),
                                   maxResults=50).execute()["items"]
        subs = {c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in chans}

        for v in vids:
            s, st = v["snippet"], v["statistics"]
            db.execute("INSERT OR IGNORE INTO videos VALUES (?,?,?,?,?,?,?,?,?)",
                       (v["id"], niche, s["title"], s["channelId"], s["channelTitle"],
                        subs.get(s["channelId"], 0), s["publishedAt"],
                        iso_to_sec(v["contentDetails"]["duration"]),
                        "https://youtu.be/" + v["id"]))
            db.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)",
                       (v["id"], now, int(st.get("viewCount", 0)),
                        int(st.get("likeCount", 0)), int(st.get("commentCount", 0))))

# ---------- CHUNK 4: re-check videos we already know ----------
known = [r[0] for r in db.execute(
    """SELECT id FROM videos
       WHERE published_at > ?
         AND id NOT IN (SELECT video_id FROM snapshots WHERE taken_at = ?)""",
    (since, now))]
print("re-checking", len(known), "known videos")

for i in range(0, len(known), 50):
    vids = yt.videos().list(part="statistics",
                            id=",".join(known[i:i + 50])).execute()["items"]
    for v in vids:
        st = v["statistics"]
        db.execute("INSERT INTO snapshots VALUES (?,?,?,?,?)",
                   (v["id"], now, int(st.get("viewCount", 0)),
                    int(st.get("likeCount", 0)), int(st.get("commentCount", 0))))

db.commit()
print("done")