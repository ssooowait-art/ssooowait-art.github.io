#!/usr/bin/env python3
"""Tell Bing/Yandex (api.indexnow.org) and Naver that pages changed.

Run after a push is live:  py -I _tools/indexnow.py            (all sitemap URLs)
                           py -I _tools/indexnow.py /slug/ ...  (only these paths)
"""
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOST = "hotelyarr.com"
KEY = (ROOT / "_tools" / "indexnow.key").read_text().strip()
urls = [f"https://{HOST}{p}" for p in sys.argv[1:]] or re.findall(
    r"<loc>(.*?)</loc>", (ROOT / "sitemap.xml").read_text("utf-8"))
body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
for endpoint in ("https://api.indexnow.org/indexnow", "https://searchadvisor.naver.com/indexnow"):
    req = urllib.request.Request(endpoint, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(endpoint, r.status, f"{len(urls)} urls")
    except Exception as e:  # report and keep going
        print(endpoint, "failed:", e)
