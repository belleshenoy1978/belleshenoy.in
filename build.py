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
VENUE_FIX = {"W3099145082": "Fungal Diversity 27: 197–211",  # OpenAlex lacks the journal
             "W2841642689": "Mycosphere 1: 65–72"}
# Authors whose name short_name() cannot abbreviate correctly, by OpenAlex author ID
NAME_FIX = {"A5169108213": "Ann Rose C. O."}  # given name "Ann Rose"; short_name gives "A.R.C. O."
# DOIs not yet active at doi.org: link the article page for the time being (user, 30 Dec 2026).
# Remove an entry once its DOI resolves. 10.59265/mycoasia.2026-09 resolved and was removed on
# 1 Jan 2027; checked at doi.org, it redirects to www.mycoasia.org/202609.
DOI_PENDING = {}
LINK_FIX = {"W2841642689": "https://www.mycosphere.org/pdf/MC1_7.pdf",  # no DOI: link the publisher's PDF
            "W3099145082": "https://www.researchgate.net/publication/283863088_Morpho-molecular_characterisation_and_epitypification_of_Colletotrichum_capsici_Glomerellaceae_Sordariomycetes_the_causative_agent_of_anthracnose_in_chilli",
            "W2519263451": "http://irgu.unigoa.ac.in/drs/handle/unigoa/1830",  # Cryptogamie Mycologie, copy at Goa University
            "W318967842": "https://www.cabidigitallibrary.org/doi/10.5555/20073166750",
            "W995772351": "https://research.monash.edu/en/publications/pseudohalonectria-miscanthicola-sp-nov-and-three-interesting-fung"}  # Cryptogamie Mycologie, CABI record
GENERA = ("Paliphora Polyschema Rattania Spadicoides Colletotrichum Candida Vibrio Neodevriesia Sporidesmium Echinosphaeria Vermiculariopsiella "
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
    p = os.path.join(ROOT, "data", "extra-publications.json")
    if os.path.exists(p):
        extras = json.load(open(p, encoding="utf-8"))
        for e in extras:
            url = ("https://api.openalex.org/works/doi:" + e["doi"]) if e.get("doi") and not e["doi"].startswith("http") \
                else ("https://api.openalex.org/works/" + e["openalex"]) if e.get("openalex") else None
            if url:
                try:
                    w = get(url)
                    e["cites"], e["openalex"] = w.get("cited_by_count", 0), w["id"].rsplit("/", 1)[-1]
                    e["oa"] = e.get("oa_manual") or published_oa(w)  # oa_manual: free at the publisher but OpenAlex doesn't know
                    e["author_ids"] = {a["author"]["display_name"]: a["author"]["id"].rsplit("/", 1)[-1]
                                       for a in w.get("authorships", []) if a["author"].get("id")}
                except Exception as ex:
                    print("OpenAlex lookup failed for", url, ex)
        json.dump(extras, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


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
        aid = (a["author"].get("id") or "").rsplit("/", 1)[-1]
        n = html.escape(NAME_FIX.get(aid) or short_name(a["author"]["display_name"]))
        if aid == AUTHOR_ID:
            n = "<b>%s</b>" % n
        elif aid:
            n = '<a class="au" href="https://openalex.org/authors/%s" title="%s on OpenAlex">%s</a>' % (
                aid, html.escape(a["author"]["display_name"]), n)
        names.append(n)
    if len(names) > 8:
        mine = [n for n in names if n.startswith("<b>")]
        shown = names[:3]
        if mine and mine[0] not in shown:
            shown += ["&hellip;", mine[0]]
        return ", ".join(shown) + " <span class=\"etal\">+ %d co-authors</span>" % (len(names) - len(shown) + (1 if "&hellip;" in shown else 0))
    return ", ".join(names)


def published_oa(w):
    """Open access only if the published version is free to read (a free preprint does not count)."""
    return any(l.get("is_oa") and l.get("version") in ("publishedVersion", None) and (l.get("source") or {}).get("type") != "repository"
               for l in w.get("locations", [])) if (w.get("open_access") or {}).get("is_oa") else False


def link_extra_authors(au, ids):
    """Link co-author names (plain text) to OpenAlex profiles when exactly one authorship shares the surname."""
    def one(name):
        if not name or name.startswith("<b>"):
            return name
        sur = re.split(r"[\s.]+", name.strip())[-1].lower()
        hit = [i for dn, i in ids.items() if dn.split()[-1].lower() == sur and i != AUTHOR_ID]
        return ('<a class="au" href="https://openalex.org/authors/%s">%s</a>' % (hit[0], name)) if len(hit) == 1 else name
    return ", ".join(one(x.strip()) for x in au.split(", "))


def extra_works():
    """Publications OpenAlex does not have (e.g. without a DOI): data/extra-publications.json, a list of
    {"title", "year", "type", "venue", "doi", "authors"} (authors as plain text, own name in **bold**)."""
    p = os.path.join(ROOT, "data", "extra-publications.json")
    if not os.path.exists(p):
        return []
    out = []
    for e in json.load(open(p, encoding="utf-8")):
        au = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(e.get("authors", "")))
        au = link_extra_authors(au, e.get("author_ids") or {})
        doi = e.get("doi", "")
        out.append({"title": e["title"], "year": int(e["year"]), "type": e.get("type", "article"),
                    "venue": e.get("venue", ""), "doi": ("https://doi.org/" + doi) if doi and not doi.startswith("http") else doi,
                    "cites": e.get("cites") or 0, "wid": e.get("openalex", ""), "authors": au, "oa": bool(e.get("oa")) or (e.get("openalex") or "-").lower() in OA_EXTRA,
                    "lead": au.startswith("<b>"), "date": e.get("date", "")})
    return out


def is_lead(w):
    """True when Dr Shenoy is first or corresponding author."""
    for a in w["authorships"]:
        if (a["author"].get("id") or "").endswith(AUTHOR_ID):
            return a.get("author_position") == "first" or bool(a.get("is_corresponding"))
    return False


def excluded_dois():
    """DOIs to leave off the site: data/exclude-publications.json, a list of {"doi", "why"}."""
    p = os.path.join(ROOT, "data", "exclude-publications.json")
    return {e["doi"].lower() for e in json.load(open(p, encoding="utf-8"))} if os.path.exists(p) else set()


def oa_dois():
    """Papers free to read at the publisher that OpenAlex does not mark as open access:
    data/open-access-extra.json, a list of {"doi", "note"} (added on the author's word)."""
    p = os.path.join(ROOT, "data", "open-access-extra.json")
    return {(e.get("doi") or e.get("openalex")).lower() for e in json.load(open(p, encoding="utf-8"))} if os.path.exists(p) else set()


def clean_works(raw):
    out, seen = [], set()
    for w in raw["results"]:
        if w["type"] in ("dataset", "peer-review", "paratext", "preprint"):
            continue
        if (w.get("doi") or "").lower().replace("https://doi.org/", "") in excluded_dois():
            continue
        key = re.sub(r"[^a-z]", "", (w["title"] or "").lower())[:60]
        if not w.get("title") or key in seen:
            continue
        seen.add(key)
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        if src.lower().startswith("springer ebooks"):
            src = "Springer"
        m = re.search(r"10\.59265/mycoasia\.(\d{4})-(\d+)", w.get("doi") or "", re.I)
        if m:  # MycoAsia DOIs are deposited via Zenodo, so OpenAlex names Zenodo as the source
            src = "MycoAsia %s/%s" % (m.group(1), m.group(2))
        src = VENUE_FIX.get(w["id"].rsplit("/", 1)[-1], src)
        out.append({"title": w["title"], "year": w["publication_year"], "type": w["type"],
                    "venue": src, "doi": DOI_PENDING.get((w.get("doi") or "").lower(), w.get("doi")) or LINK_FIX.get(w["id"].rsplit("/", 1)[-1], ""), "cites": w.get("cited_by_count", 0), "wid": w["id"].rsplit("/", 1)[-1],
                    "authors": authors_html(w), "lead": is_lead(w), "date": w.get("publication_date") or "",
                    "oa": published_oa(w) or (w.get("doi") or "").lower().replace("https://doi.org/", "") in OA_EXTRA
                    or w["id"].rsplit("/", 1)[-1].lower() in OA_EXTRA})
    for e in extra_works():
        key = re.sub(r"[^a-z]", "", e["title"].lower())[:60]
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


TYPE_LABEL = {"article": "Article", "review": "Review", "book": "Book", "book-chapter": "Chapter",
              "editorial": "Editorial", "abstract": "Abstract", "preprint": "Preprint", "dissertation": "PhD thesis"}


def cited_by_url(p):
    """OpenAlex list of the works that cite this paper."""
    return "https://openalex.org/works?filter=cites:%s&sort=publication_year:desc" % p["wid"]


OA_EXTRA = oa_dois()
OA_ICON = ('<svg class="oa" viewBox="0 0 24 36" role="img" aria-label="Open access"><title>Open access</title>'
           '<path d="M7 21V10a5 5 0 0 1 10 0v3" fill="none" stroke="#F68212" stroke-width="3.6" stroke-linecap="round"/>'
           '<circle cx="12" cy="25.5" r="7.5" fill="none" stroke="#F68212" stroke-width="3.6"/>'
           '<circle cx="12" cy="25.5" r="2.6" fill="#F68212"/></svg>')
def pub_item(p):
    link = '<a class="doi" href="%s">%s</a>' % (html.escape(p["doi"]), html.escape(p["doi"].replace("https://doi.org/", "doi:")) if "doi.org/" in p["doi"] else ("PDF" if p["doi"].lower().endswith(".pdf") else "ResearchGate" if "researchgate.net" in p["doi"] else re.sub(r"^https?://(www\.)?", "", p["doi"]).rstrip("/"))) if p["doi"] else ""
    cites = ('<a class="cites" href="%s" title="See the works that cite this paper">%d citation%s &rarr;</a>' % (cited_by_url(p), p["cites"], "" if p["cites"] == 1 else "s")) if p["cites"] and p.get("wid") else ""
    oa = OA_ICON if p.get("oa") else ""
    return ('<li class="pub%s" data-year="%d" data-text="%s"><span class="ptype t-%s">%s</span>'
            '<p class="ptitle">%s%s</p><p class="pauthors">%s</p>'
            '<p class="pmeta"><span class="venue">%s</span> %s %s</p></li>') % (
        " is-oa" if oa else "", p["year"], html.escape((p["title"] + " " + p["venue"]).lower()),
        re.sub(r"[^a-z]+", "-", TYPE_LABEL.get(p["type"], "Work").lower()), TYPE_LABEL.get(p["type"], "Work"),
        oa, italicise(p["title"]), p["authors"], html.escape(p["venue"]), link, cites)


def write_page(path, page):
    """Write a page, filling the footer's "Last updated" (IST). A page whose content is unchanged keeps
    its old time, so the weekly publication job only commits (and the date only moves) on real changes."""
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    t = datetime.datetime.now(ist)
    stamp = f"{t.day} {t:%B %Y}, {t.hour % 12 or 12}:{t:%M} {t:%p} IST"
    pat = re.compile(r"Last updated: [^<]*")
    try:
        old = open(path, encoding="utf-8").read()
        m = pat.search(old)
        if m and pat.sub("", old) == page.replace("@@UPDATED@@", "").replace("Last updated: ", ""):
            stamp = m.group(0)[len("Last updated: "):]
    except OSError:
        pass
    open(path, "w", encoding="utf-8", newline="\n").write(page.replace("@@UPDATED@@", stamp))


def build():
    posts = load_posts()
    works = clean_works(json.load(open(os.path.join(ROOT, "data", "openalex-works.json"), encoding="utf-8")))
    author = json.load(open(os.path.join(ROOT, "data", "openalex-author.json"), encoding="utf-8"))
    counts = sorted((p["cites"] for p in works), reverse=True)
    # Citation figures are OpenAlex's own author-profile numbers, so they match what readers see on OpenAlex.
    # (Summing the listed works would add citations of papers OpenAlex does not credit to this author.)
    stats = {"works": len(works), "cites": author["cited_by_count"], "h": author["summary_stats"]["h_index"]}
    # Newest first: by year, then by publication date within the year (works without a date go last in their year).
    works.sort(key=lambda p: p["title"].lower())
    works.sort(key=lambda p: (p["year"], p.get("date") or ""), reverse=True)
    years = sorted({p["year"] for p in works}, reverse=True)
    first_year = min(years)
    featured = sorted((p for p in works if p.get("lead") and p["type"] != "dissertation"), key=lambda p: -p["cites"])[:6]
    groups = []
    for y in years:
        items = "".join(pub_item(p) for p in works if p["year"] == y)
        groups.append('<section class="year" data-year="%d"><h3>%d</h3><ol>%s</ol></section>' % (y, y, items))
    feat = "".join(
        '<article class="feat"><p class="fyear">%d &middot; %s</p><h3><a href="%s">%s</a></h3><p class="fcites"><a href="%s" title="See the works that cite this paper"><b>%s</b> citations &rarr;</a></p></article>'
        % (p["year"], html.escape(p["venue"]), html.escape(p["doi"] or ("https://openalex.org/" + p["wid"])), italicise(p["title"]), cited_by_url(p), format(p["cites"], ","))
        for p in featured)
    photo = "assets/photo.jpg" if os.path.exists(os.path.join(ROOT, "assets", "photo.jpg")) else ""
    portrait = ('<div class="portrait-wrap"><img class="portrait" src="%s" alt="Belle Damodara Shenoy" width="360" height="360">'
                '</div>' % photo) if photo \
        else '<div class="portrait monogram" aria-hidden="true">BDS</div>'
    today = datetime.date.today()
    page = open(os.path.join(ROOT, "template.html"), encoding="utf-8").read()
    for k, v in {
        "@@PORTRAIT@@": portrait,
        "@@N_WORKS@@": str(stats["works"]),
        "@@N_CITES@@": format(stats["cites"], ","),
        "@@ALL_CITING@@": "https://openalex.org/works?filter=cites:%s&sort=publication_year:desc" % "|".join(p["wid"] for p in works if p.get("wid") and p["cites"]),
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
        "@@CSS_VER@@": css_ver(),
        "@@HELP_VER@@": css_ver("help.js"),
    }.items():
        page = page.replace(k, v)
    write_page(os.path.join(ROOT, "index.html"), page)
    build_visitors()
    build_sitemap([])
    print("built index.html:", stats, "years", first_year, "-", years[0])


# ---------------------------------------------------------------- blog
NAV = ('<a href="/#about">About</a><a href="/#research">Research</a><a href="/#publications">Publications</a>'
       '<a href="/#teaching">Teaching</a><a href="/#mentoring">Students</a><a class="keep" href="/blog/">Blog</a><a href="/#contact">Contact</a>')


GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-QX16ZXV3LH"></script>\n'
      "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag('js',new Date());gtag('config','G-QX16ZXV3LH');</script>")


def css_ver(name="style.css"):
    import hashlib
    return hashlib.md5(open(os.path.join(ROOT, "assets", name), "rb").read()).hexdigest()[:8]


def shell(title, desc, canonical, body, image=None):
    img = image or SITE + "/assets/photo.jpg"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{html.escape(title, quote=True)}">
<meta property="og:description" content="{html.escape(desc, quote=True)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css?v={css_ver()}">
</head>
<body>
<header class="top scrolled"><div class="wrap bar"><a class="mark" href="/">Belle D. Shenoy</a><nav>{NAV}</nav></div></header>
<main>
{body}
</main>
<footer><div class="wrap"><span>&copy; {datetime.date.today().year} Belle Damodara Shenoy</span><span>Last updated: @@UPDATED@@</span></div></footer>
</body>
</html>
"""


def plain(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def post_card(p, lazy=True):
    img = ('<img src="/%s" alt="" loading="%s">' % (p["img"], "lazy" if lazy else "eager")) if p.get("img") else '<span class="ph"></span>'
    return ('<a class="post-card" href="/blog/%s/">%s<div><time>%s</time><h3>%s</h3></div></a>'
            % (p["slug"], img, html.escape(p["date"]), html.escape(p["title"])))


def body_html(paras):
    out, ul = [], []
    for para in paras:
        if para.startswith("<li>"):
            ul.append(para)
            continue
        if ul:
            out.append("<ul>%s</ul>" % "".join(ul)); ul = []
        out.append("<p>%s</p>" % para)
    if ul:
        out.append("<ul>%s</ul>" % "".join(ul))
    return "\n".join(out)


def load_posts():
    p = os.path.join(ROOT, "data", "blog.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def build_blog(posts):
    bdir = os.path.join(ROOT, "blog")
    os.makedirs(bdir, exist_ok=True)
    cards = "".join(post_card(p, i > 5) for i, p in enumerate(posts))
    index = ('<section class="page-head"><div class="wrap"><p class="eyebrow">Blog</p><h1>Notes, news and <em>reflections</em></h1>'
             '<p class="lede">Research updates, training programmes, MycoAsia and the occasional story from the road.</p></div></section>'
             '<section class="block" style="border-top:0;padding-top:10px"><div class="wrap"><div class="blog-teasers">%s</div></div></section>' % cards)
    write_page(os.path.join(bdir, "index.html"),
        shell("Blog · Belle Damodara Shenoy", "Research updates, training programmes, MycoAsia news and reflections by Dr Belle Damodara Shenoy.", SITE + "/blog/", index))
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        pager = '<nav class="pager">%s%s</nav>' % (
            ('<a href="/blog/%s/"><small>&larr; Newer</small>%s</a>' % (newer["slug"], html.escape(newer["title"]))) if newer else "<span></span>",
            ('<a href="/blog/%s/" style="text-align:right"><small>Older &rarr;</small>%s</a>' % (older["slug"], html.escape(older["title"]))) if older else "<span></span>")
        fig = ('<figure><img src="/%s" alt=""></figure>' % p["img"]) if p.get("img") and not p.get("img_is_thumb") else ""
        vid = ('<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/%s" title="Video" loading="lazy" '
               'allow="accelerometer; encrypted-media; picture-in-picture" allowfullscreen></iframe></div>' % p["video"]) if p.get("video") else ""
        art = ('<article class="post wrap"><a class="back" href="/blog/">&larr; All posts</a><h1>%s</h1><time>%s</time>%s%s<div class="body">%s</div>%s</article>'
               % (html.escape(p["title"]), html.escape(p["date"]), fig, vid, body_html(p["body"]), pager))
        d = os.path.join(bdir, p["slug"])
        os.makedirs(d, exist_ok=True)
        desc = plain(" ".join(p["body"]))[:155]
        write_page(os.path.join(d, "index.html"),
            shell(p["title"] + " · Belle Damodara Shenoy", desc, "%s/blog/%s/" % (SITE, p["slug"]), art,
                  (SITE + "/" + p["img"]) if p.get("img") else None))


def map_centres(world):
    """Centre of each country's largest outline, in map coordinates (for the visitor dots)."""
    out = {}
    for iso, _name, d in world["countries"]:
        best = None
        for ring in re.findall(r"M([^Z]+)Z", d):
            pts = [tuple(map(float, xy.split())) for xy in ring.split("L")]
            a = cx = cy = 0.0
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                cross = x1 * y2 - x2 * y1
                a += cross
                cx += (x1 + x2) * cross
                cy += (y1 + y2) * cross
            if a and (best is None or abs(a) > abs(best[0])):
                best = (a, cx / (3 * a), cy / (3 * a))
        if best:
            out[iso] = [round(best[1], 1), round(best[2], 1)]
    return out


def build_visitors():
    """/visitors/: world map with a dot per country visitors came from. Counts come from
    www.mycoasia.in/api/visitor-map (site 'bs') in the browser via assets/visitors.js, as on www.mycoasia.org."""
    world = json.load(open(os.path.join(ROOT, "data", "world_map.json"), encoding="utf-8"))
    meta = {"centres": map_centres(world), "names": {iso: name for iso, name, _d in world["countries"]}}
    small = {"SG": ("Singapore", 103.8, 1.35), "HK": ("Hong Kong", 114.17, 22.3), "MO": ("Macao", 113.54, 22.2),
             "TW": ("Taiwan", 120.96, 23.7), "BH": ("Bahrain", 50.56, 26.07), "MV": ("Maldives", 73.22, 3.2),
             "QA": ("Qatar", 51.2, 25.3), "MT": ("Malta", 14.4, 35.9), "MU": ("Mauritius", 57.55, -20.3),
             "BN": ("Brunei", 114.7, 4.5), "XK": ("Kosovo", 20.9, 42.6), "PR": ("Puerto Rico", -66.5, 18.2),
             "LU": ("Luxembourg", 6.13, 49.8)}
    for iso, (name, lon, lat) in small.items():
        meta["names"].setdefault(iso, name)
        meta["centres"].setdefault(iso, [round((lon + 180) * 1000 / 360, 1), round(233.2 - lat * 1000 / 360, 1)])
    land = "".join('<path d="%s"/>' % d for _iso, _name, d in world["countries"])
    body = f"""<section class="block visit-page"><div class="wrap">
  <p class="kicker k1">Visitors</p>
  <h1 class="visit-h1">Visitors around the world</h1>
  <p class="visit-lede">Where visitors to this website come from. Each visitor is counted once a day.</p>
  <p class="visit-periods" role="group" aria-label="Period">
    <button type="button" data-period="all" aria-pressed="true">All time</button>
    <button type="button" data-period="365" aria-pressed="false">Last 12 months</button>
    <button type="button" data-period="30" aria-pressed="false">Last 30 days</button>
  </p>
  <p class="visit-summary" aria-live="polite">Loading visitor numbers…</p>
  <figure class="world-map">
    <svg viewBox="0 0 {int(world['width'])} {int(world['height'])}" role="img" aria-labelledby="map-title">
      <title id="map-title">World map with a dot for each country visitors came from</title>
      <g class="land" fill="#d5e3e6" stroke="#d5e3e6">{land}</g><g class="dots" fill="#13808a" stroke="#fff"></g>
    </svg>
    <figcaption class="map-legend">Each dot is a country visitors came from; bigger dots, more visitors.</figcaption>
  </figure>
  <div class="table-scroll"><table class="visit-table" hidden>
    <thead><tr><th>Country</th><th>Visitors</th><th>Share</th></tr></thead><tbody></tbody>
  </table></div>
  <p class="visit-note">Countries are looked up from each visitor's network address, which is never stored; only daily counts per country are kept. No cookies are used.</p>
</div></section>
<script type="application/json" id="map-meta">{json.dumps(meta, separators=(",", ":"))}</script>
<script src="/assets/visitors.js" defer></script>"""
    page = shell("Visitors around the world – Belle Damodara Shenoy",
                 "Where visitors to www.belleshenoy.in come from: a world map of daily visitor counts by country.",
                 SITE + "/visitors/", body)
    # same menu as the home page (11 Dec 2026)
    page = page.replace("<nav>" + NAV + "</nav>", '<nav><a href="/#about">About</a><a href="/#research">Research</a><a href="/#projects">Projects</a>'
                        '<a class="keep" href="/#publications">Publications</a><a href="/#teaching">Teaching</a><a href="/#contact" class="cta">Contact</a></nav>')
    # a thin, numbers-only page: kept out of search results (SEO, 16 Dec 2026)
    page = page.replace("</head>", '<meta name="robots" content="noindex, follow">\n' + GA + "\n</head>")
    d = os.path.join(ROOT, "visitors")
    os.makedirs(d, exist_ok=True)
    write_page(os.path.join(d, "index.html"), page)


def build_sitemap(posts):
    # the home page only: the visitors page is noindex (SEO, 16 Dec 2026)
    urls = [SITE + "/"]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % "".join(
        "  <url><loc>%s</loc></url>\n" % u for u in urls)
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n").write(xml)
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8", newline="\n").write("User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % SITE)


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        refresh()
    build()
