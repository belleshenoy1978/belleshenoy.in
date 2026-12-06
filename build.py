"""Builds www.belleshenoy.in (index.html) from data/openalex-*.json.

Refresh the publication data, then rebuild:
    python build.py --refresh     # re-download from OpenAlex, then build
    python build.py               # build from the saved data
"""
import datetime
import html
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
AUTHOR_ID = "A5041311537"
ORCID = "0000-0002-4146-5176"
SITE = "https://www.belleshenoy.in"

# Scientific names to set in italics (genus names; an epithet that follows is italicised with it)
GENERA = ("Colletotrichum Candida Vibrio Neodevriesia Sporidesmium Echinosphaeria Vermiculariopsiella "
          "Pseudohalonectria Oxydothis Chalara Sorocybe Caliciopsis Exiguobacterium Bahusutrabeeja "
          "Diplococcium Natarajania Mangifera Geotrichum Pleurotus Metarhizium Beauveria").split()
NOT_EPITHET = set("sp spp nov and are from causing using species complex associated with in of involved can "
                  "marker sequence the a on as is gen var sterol strains strain isolates".split())


def refresh():
    def get(url):
        req = urllib.request.Request(url, headers={"User-Agent": "belleshenoy.in-build/1.0"})
        return json.load(urllib.request.urlopen(req, timeout=60))
    works = get("https://api.openalex.org/works?filter=author.id:%s&per-page=200&sort=publication_year:desc" % AUTHOR_ID)
    author = get("https://api.openalex.org/authors/" + AUTHOR_ID)
    json.dump(works, open(os.path.join(ROOT, "data", "openalex-works.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(author, open(os.path.join(ROOT, "data", "openalex-author.json"), "w", encoding="utf-8"), ensure_ascii=False)


def italicise(title):
    t = html.escape(title, quote=False)
    abbrevs = "|".join(sorted({g[0] for g in GENERA}))
    pat = re.compile(r"\b((?:%s)|(?:%s)\.)(\s+([a-z][a-z-]+))?" % ("|".join(GENERA), abbrevs))

    def rep(m):
        genus, ep = m.group(1), m.group(3)
        if genus.endswith(".") and not ep:
            return m.group(0)
        if ep and ep not in NOT_EPITHET:
            return "<i>%s %s</i>" % (genus, ep)
        return "<i>%s</i>%s" % (genus, m.group(2) or "") if not genus.endswith(".") else m.group(0)
    return pat.sub(rep, t)


def short_name(name):
    parts = name.replace(".", ". ").split()
    if len(parts) == 1:
        return name
    initials = "".join(p[0] + "." for p in parts[:-1] if p[0].isalpha())
    return "%s %s" % (initials, parts[-1])


def authors_html(w):
    names = []
    for a in w["authorships"]:
        n = html.escape(short_name(a["author"]["display_name"]))
        if (a["author"].get("id") or "").endswith(AUTHOR_ID):
            n = "<b>%s</b>" % n
        names.append(n)
    if len(names) > 8:
        mine = [n for n in names if n.startswith("<b>")]
        shown = names[:3]
        if mine and mine[0] not in shown:
            shown += ["&hellip;", mine[0]]
        return ", ".join(shown) + " <span class=\"etal\">+ %d co-authors</span>" % (len(names) - len(shown) + (1 if "&hellip;" in shown else 0))
    return ", ".join(names)


def extra_works():
    """Publications OpenAlex does not have (e.g. without a DOI): data/extra-publications.json, a list of
    {"title", "year", "type", "venue", "doi", "authors"} (authors as plain text, own name in **bold**)."""
    p = os.path.join(ROOT, "data", "extra-publications.json")
    if not os.path.exists(p):
        return []
    out = []
    for e in json.load(open(p, encoding="utf-8")):
        au = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(e.get("authors", "")))
        out.append({"title": e["title"], "year": int(e["year"]), "type": e.get("type", "article"),
                    "venue": e.get("venue", ""), "doi": e.get("doi", ""), "cites": 0, "authors": au})
    return out


def clean_works(raw):
    out, seen = [], set()
    for w in raw["results"]:
        if w["type"] in ("dataset", "peer-review", "paratext"):
            continue
        key = re.sub(r"[^a-z]", "", (w["title"] or "").lower())[:60]
        if not w.get("title") or key in seen:
            continue
        seen.add(key)
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        if src.lower().startswith("springer ebooks"):
            src = "Springer"
        out.append({"title": w["title"], "year": w["publication_year"], "type": w["type"],
                    "venue": src, "doi": w.get("doi") or "", "cites": w.get("cited_by_count", 0),
                    "authors": authors_html(w)})
    for e in extra_works():
        key = re.sub(r"[^a-z]", "", e["title"].lower())[:60]
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


TYPE_LABEL = {"article": "Article", "review": "Review", "book": "Book", "book-chapter": "Chapter",
              "editorial": "Editorial", "preprint": "Preprint", "dissertation": "PhD thesis"}


def pub_item(p):
    link = '<a class="doi" href="%s">%s</a>' % (html.escape(p["doi"]), html.escape(p["doi"].replace("https://doi.org/", "doi:"))) if p["doi"] else ""
    cites = '<span class="cites">%d citations</span>' % p["cites"] if p["cites"] else ""
    return ('<li class="pub" data-year="%d" data-text="%s"><span class="ptype">%s</span>'
            '<p class="ptitle">%s</p><p class="pauthors">%s</p>'
            '<p class="pmeta"><span class="venue">%s</span> %s %s</p></li>') % (
        p["year"], html.escape((p["title"] + " " + p["venue"]).lower()), TYPE_LABEL.get(p["type"], "Work"),
        italicise(p["title"]), p["authors"], html.escape(p["venue"]), link, cites)


def build():
    works = clean_works(json.load(open(os.path.join(ROOT, "data", "openalex-works.json"), encoding="utf-8")))
    author = json.load(open(os.path.join(ROOT, "data", "openalex-author.json"), encoding="utf-8"))
    stats = {"works": len(works), "cites": author["cited_by_count"], "h": author["summary_stats"]["h_index"]}
    works.sort(key=lambda p: (-p["year"], p["title"].lower()))
    years = sorted({p["year"] for p in works}, reverse=True)
    first_year = min(years)
    featured = sorted(works, key=lambda p: -p["cites"])[:6]
    groups = []
    for y in years:
        items = "".join(pub_item(p) for p in works if p["year"] == y)
        groups.append('<section class="year" data-year="%d"><h3>%d</h3><ol>%s</ol></section>' % (y, y, items))
    feat = "".join(
        '<article class="feat"><p class="fyear">%d &middot; %s</p><h3><a href="%s">%s</a></h3><p class="fcites"><b>%s</b> citations</p></article>'
        % (p["year"], html.escape(p["venue"]), html.escape(p["doi"]), italicise(p["title"]), format(p["cites"], ","))
        for p in featured)
    photo = "assets/photo.jpg" if os.path.exists(os.path.join(ROOT, "assets", "photo.jpg")) else ""
    portrait = ('<img class="portrait" src="%s" alt="Belle Damodara Shenoy" width="360" height="360">' % photo) if photo \
        else '<div class="portrait monogram" aria-hidden="true">BDS</div>'
    today = datetime.date.today()
    page = open(os.path.join(ROOT, "template.html"), encoding="utf-8").read()
    for k, v in {
        "@@PORTRAIT@@": portrait,
        "@@N_WORKS@@": str(stats["works"]),
        "@@N_CITES@@": format(stats["cites"], ","),
        "@@H@@": str(stats["h"]),
        "@@SINCE@@": str(first_year),
        "@@FEATURED@@": feat,
        "@@PUBS@@": "".join(groups),
        "@@YEAR_OPTS@@": "".join('<option value="%d">%d</option>' % (y, y) for y in years),
        "@@ASOF@@": today.strftime("%B %Y"),
        "@@THIS_YEAR@@": str(today.year),
        "@@ORCID@@": ORCID,
        "@@AUTHOR_ID@@": AUTHOR_ID,
        "@@SITE@@": SITE,
    }.items():
        page = page.replace(k, v)
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8", newline="\n").write(page)
    print("built index.html:", stats, "years", first_year, "-", years[0])


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        refresh()
    build()
