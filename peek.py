import sqlite3

db = sqlite3.connect("clips.db")
print("videos:", db.execute("SELECT COUNT(*) FROM videos").fetchone()[0])
print("snapshots:", db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0])

rows = db.execute("""SELECT v.title, s.views FROM videos v
                     JOIN snapshots s ON s.video_id = v.id
                     ORDER BY s.views DESC LIMIT 5""").fetchall()
for title, views in rows:
    print(views, "-", title[:60])