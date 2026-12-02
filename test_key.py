import os
from googleapiclient.discovery import build

key = os.environ["YT_API_KEY"]
yt = build("youtube", "v3", developerKey=key)

r = yt.videos().list(part="snippet,statistics", chart="mostPopular",
                     maxResults=3, regionCode="US").execute()

for v in r["items"]:
    print(v["snippet"]["title"], "-", v["statistics"]["viewCount"], "views")