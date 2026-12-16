"""Tell Bing, Yandex and the other IndexNow search engines about www.belleshenoy.in's pages (SEO, 16 Dec 2026).

    python tools/indexnow_submit.py            # every URL in the live sitemap
    python tools/indexnow_submit.py URL ...    # only these (e.g. a new article and its PDF)

Run after the push has gone live. The key is the file <key>.txt at the repo root, served at /<key>.txt.
"""
import json
import re
import sys
import urllib.request

SITE = "https://www.belleshenoy.in"
KEY = "e93a51c7d2b84f0a96c1e5b70d4f28a3"


def main():
    urls = sys.argv[1:]
    if not urls:
        with urllib.request.urlopen(SITE + "/sitemap.xml", timeout=60) as r:
            urls = re.findall(r"<loc>([^<]+)</loc>", r.read().decode("utf-8"))
    body = json.dumps({"host": "www.belleshenoy.in", "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt",
                       "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print(len(urls), "URLs:", r.status)
    except urllib.error.HTTPError as e:
        print(len(urls), "URLs:", e.code, e.read().decode()[:200])


if __name__ == "__main__":
    main()
