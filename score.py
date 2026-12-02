import sqlite3
import numpy as np
import pandas as pd


WEIGHTS = {"velocity": 0.50, "engagement": 0.20, "size_ratio": 0.20, "recency": 0.10}
MAX_AGE_HOURS = 48      # ignore videos older than this
MIN_LENGTH_SEC = 480    # only long videos (8+ min) as clip sources
MIN_GAP_HOURS = 0.5     # need readings at least this far apart to measure speed
MAX_STALE_HOURS = 12    # ignore videos we haven't re-checked recently
TOP_N = 25


db = sqlite3.connect("clips.db")
videos = pd.read_sql("SELECT * FROM videos", db)
snaps = pd.read_sql("SELECT * FROM snapshots", db)
snaps["taken_at"] = pd.to_datetime(snaps["taken_at"])

# ---------- CHUNK 3: latest reading vs the one before it ----------
snaps = snaps.sort_values(["video_id", "taken_at"])
snaps["prev_views"] = snaps.groupby("video_id")["views"].shift(1)
snaps["prev_time"] = snaps.groupby("video_id")["taken_at"].shift(1)
latest = snaps.groupby("video_id").tail(1)
df = videos.merge(latest, left_on="id", right_on="video_id")

# ---------- CHUNK 4: calculate the signals ----------
published = pd.to_datetime(df["published_at"], utc=True).dt.tz_localize(None)
now = pd.Timestamp.now(tz="UTC").tz_localize(None)
df["age_h"] = (now - published).dt.total_seconds() / 3600
df["stale_h"] = (now - df["taken_at"]).dt.total_seconds() / 3600
gap_h = (df["taken_at"] - df["prev_time"]).dt.total_seconds() / 3600

growth = (df["views"] - df["prev_views"]) / gap_h
lifetime = df["views"] / df["age_h"].clip(lower=1)
df["views_per_hour"] = growth.where(gap_h >= MIN_GAP_HOURS, lifetime).clip(lower=0)

df["velocity"] = np.log1p(df["views_per_hour"])
df["engagement"] = (df["likes"] + 2 * df["comments"]) / df["views"].clip(lower=1)
df["size_ratio"] = df["views"] / df["channel_subs"].clip(lower=1000)
df["recency"] = np.exp(-df["age_h"] / 36)

# ---------- CHUNK 5: turn signals into one score ----------
for col in ["velocity", "engagement", "size_ratio"]:
    df[col] = df.groupby("niche")[col].rank(pct=True)
df["score"] = sum(WEIGHTS[k] * df[k] for k in WEIGHTS)

# ---------- CHUNK 6: print the ranked list ----------
fresh = df[(df["age_h"] <= MAX_AGE_HOURS) & (df["duration_sec"] >= MIN_LENGTH_SEC)
           & (df["stale_h"] <= MAX_STALE_HOURS)]
for niche, g in fresh.groupby("niche"):
    print("\n==", niche.upper(), "==")
    for _, r in g.sort_values("score", ascending=False).head(TOP_N).iterrows():
        print(f"[{r['score']:.2f}] {r['views_per_hour']:,.0f} views/hr | {r['title'][:60]}")
        print(f"       {r['channel_name']} | {r['url']}")