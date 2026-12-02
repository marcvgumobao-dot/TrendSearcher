CREATE TABLE IF NOT EXISTS videos (
  id TEXT PRIMARY KEY, niche TEXT, title TEXT, channel_id TEXT,
  channel_name TEXT, channel_subs INTEGER, published_at TEXT,
  duration_sec INTEGER, url TEXT
);
CREATE TABLE IF NOT EXISTS snapshots (
  video_id TEXT, taken_at TEXT, views INTEGER, likes INTEGER, comments INTEGER
);
CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY, name TEXT, niche TEXT, platforms TEXT,
  cpm_usd REAL, min_clip_sec INTEGER, max_clip_sec INTEGER,
  deadline TEXT, rules_url TEXT, source_channel_id TEXT
);
CREATE TABLE IF NOT EXISTS clips (
  id INTEGER PRIMARY KEY, clip_group TEXT, campaign TEXT, creator TEXT,
  source_video_id TEXT, platform TEXT, url TEXT UNIQUE, posted_at TEXT,
  length_sec INTEGER, hook_type TEXT, caption TEXT,
  views_24h INTEGER, views_7d INTEGER, earned_usd REAL
);
CREATE TABLE IF NOT EXISTS live_snapshots (
  login TEXT, taken_at TEXT, viewers INTEGER, game TEXT, title TEXT
);