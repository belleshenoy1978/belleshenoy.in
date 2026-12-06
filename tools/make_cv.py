"""Make an A4 CV (HTML + PDF) from the same data that builds www.belleshenoy.in.

    python tools/make_cv.py [output.pdf]
    python tools/make_cv.py Belle-Shenoy-CV.pdf   # the copy behind the site's "Download CV" button

Publications come from data/openalex-works.json + data/extra-publications.json via build.clean_works(),
so the CV always matches the website. The PDF is printed with headless Chrome.
"""
import datetime
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build  # noqa: E402

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

GROUPS = [  # (heading, types)
    ("Research articles and reviews", ("article", "review")),
    ("Books and book chapters", ("book", "book-chapter")),
    ("Editorials", ("editorial",)),
    ("Conference abstracts", ("abstract",)),
    ("Thesis", ("dissertation",)),
]


def title_end(t):
    """Italicised title with one closing mark: '?' or '!' kept, otherwise a full stop."""
    t = build.italicise(t).rstrip(". ")
    return t if re.search(r"[?!](</i>)?$", t) else t + "."


def plain_authors(a):
    a = re.sub(r"<a [^>]*>(.*?)</a>", r"\1", a)  # drop OpenAlex links, keep <b> on own name
    return a


def link_text(url):
    if not url:
        return ""
    if "doi.org/" in url:
        d = url.split("doi.org/", 1)[1]
        return '<a href="%s">doi:%s</a>' % (html.escape(url), html.escape(d))
    return '<a href="%s">%s</a>' % (html.escape(url), html.escape(re.sub(r"^https?://(www\.)?", "", url).rstrip("/")))


def pub_li(p):
    cites = ' <span class="ct">[%d citation%s]</span>' % (p["cites"], "" if p["cites"] == 1 else "s") if p["cites"] else ""
    return ('<li>%s (%d). %s <i>%s</i>. %s%s</li>' % (
        plain_authors(p["authors"]), p["year"], title_end(p["title"]),
        html.escape(p["venue"]), link_text(p["doi"]), cites))


def main(out_pdf):
    works = build.clean_works(json.load(open(os.path.join(ROOT, "data", "openalex-works.json"), encoding="utf-8")))
    author = json.load(open(os.path.join(ROOT, "data", "openalex-author.json"), encoding="utf-8"))
    works.sort(key=lambda p: (-p["year"], p["title"].lower()))
    featured = sorted((p for p in works if p.get("lead") and p["type"] != "dissertation"), key=lambda p: -p["cites"])[:6]

    sections = []
    n = 0
    for head, types in GROUPS:
        items = [p for p in works if p["type"] in types]
        if not items:
            continue
        sections.append('<h3>%s <span class="n">(%d)</span></h3><ol start="%d">%s</ol>'
                        % (head, len(items), n + 1, "".join(pub_li(p) for p in items)))
        n += len(items)

    photo = os.path.join(ROOT, "assets", "photo.jpg").replace("\\", "/")
    today = datetime.date.today()
    feat = "".join('<li>%s (%d). %s <i>%s</i>. <span class="ct">[%s citations]</span></li>'
                   % (plain_authors(p["authors"]), p["year"], title_end(p["title"]),
                      html.escape(p["venue"]), format(p["cites"], ",")) for p in featured)

    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Curriculum Vitae – Dr. Belle Damodara Shenoy</title>
<style>
@page {{ size: A4; margin: 16mm 16mm 16mm 16mm;
  @bottom-center {{ content: "Belle Damodara Shenoy – CV – page " counter(page) " of " counter(pages); font: 8pt Georgia, serif; color: #666; }} }}
* {{ box-sizing: border-box; }}
body {{ font: 10pt/1.42 Cambria, Georgia, "Times New Roman", serif; color: #1b1b1b; margin: 0; }}
a {{ color: #1d4f7a; text-decoration: none; }}
header {{ display: flex; gap: 16px; align-items: center; border-bottom: 2.5px solid #1F5C52; padding-bottom: 10px; margin-bottom: 12px; }}
header img {{ width: 84px; height: 84px; border-radius: 50%; object-fit: cover; }}
header h1 {{ font-size: 21pt; margin: 0; letter-spacing: .01em; color: #0F2E2A; }}
header .role {{ font-size: 11pt; margin: 2px 0 6px; color: #1F5C52; }}
header .contact {{ font-size: 8.8pt; color: #333; line-height: 1.5; }}
h2 {{ font-size: 11.5pt; text-transform: uppercase; letter-spacing: .08em; color: #1F5C52; border-bottom: 1px solid #c9d8d4;
  padding-bottom: 2px; margin: 14px 0 6px; break-after: avoid; }}
h3 {{ font-size: 10.5pt; margin: 10px 0 4px; color: #0F2E2A; break-after: avoid; }}
h3 .n {{ font-weight: normal; color: #666; }}
p {{ margin: 0 0 6px; text-align: justify; }}
table.kv {{ border-collapse: collapse; width: 100%; }}
table.kv td {{ padding: 2px 0; vertical-align: top; }}
table.kv td:first-child {{ width: 30%; color: #444; padding-right: 10px; }}
ol {{ margin: 0; padding-left: 26px; }}
ol li {{ margin-bottom: 4px; break-inside: avoid; }}
ol.feat {{ padding-left: 18px; }}
.ct {{ color: #666; font-size: 8.8pt; white-space: nowrap; }}
.note {{ font-size: 8.5pt; color: #555; }}
.stats {{ display: flex; gap: 0; margin: 4px 0 6px; border: 1px solid #c9d8d4; border-radius: 6px; overflow: hidden; }}
.stats div {{ flex: 1; text-align: center; padding: 6px 4px; border-right: 1px solid #c9d8d4; }}
.stats div:last-child {{ border-right: 0; }}
.stats b {{ display: block; font-size: 14pt; color: #0F2E2A; }}
.stats span {{ font-size: 8.3pt; color: #555; }}
</style></head><body>

<header>
  <img src="file:///{photo}" alt="">
  <div>
    <h1>Dr. Belle Damodara Shenoy</h1>
    <p class="role">Scientist F · Mycologist and marine microbiologist</p>
    <div class="contact">CSIR-National Institute of Oceanography, Regional Centre Visakhapatnam,
      177/1, Opposite Radisson Blu Resort, Rushikonda, Visakhapatnam 530054, Andhra Pradesh, India<br>
      Email: <a href="mailto:shenoynio@gmail.com">shenoynio@gmail.com</a> · Mobile: +91 97631 58247 ·
      Web: <a href="https://www.belleshenoy.in">www.belleshenoy.in</a> ·
      ORCID: <a href="https://orcid.org/{build.ORCID}">{build.ORCID}</a></div>
  </div>
</header>

<h2>Profile</h2>
<p><b>Dr. Belle Damodara Shenoy</b>, Scientist F at CSIR-National Institute of Oceanography, Regional Centre
Visakhapatnam, traces fungi from India&rsquo;s mangroves and coasts to the deep sea, and shares that knowledge as
Editor-in-Chief of <i>MycoAsia – Journal of Modern Mycology</i> and creator of FungusGuru.com.
The research addresses the diversity, systematics and ecology of fungi and their associated microbial communities.
Rooted in molecular phylogenetics, the work has extended from terrestrial plant-associated fungi to marine habitats,
including mangroves, oxygen-minimum zones, abyssal sediments and oil-derived tarballs along the Indian coastline.</p>

<h2>Positions and roles</h2>
<table class="kv">
<tr><td>Present</td><td><b>Scientist F</b>, CSIR-National Institute of Oceanography, Regional Centre Visakhapatnam, Andhra Pradesh, India</td></tr>
<tr><td>Editor-in-Chief</td><td><i>MycoAsia – Journal of Modern Mycology</i> (e-ISSN 2582-7278), an international, peer-reviewed,
  diamond open-access journal (<a href="https://www.mycoasia.org">www.mycoasia.org</a>)</td></tr>
<tr><td>Creator</td><td>FungusGuru, a free AI knowledge platform on fungi with ITS-based DNA identification
  (<a href="https://www.fungusguru.com">www.fungusguru.com</a>)</td></tr>
</table>

<h2>Education</h2>
<table class="kv">
<tr><td>2007</td><td><b>PhD</b>, The University of Hong Kong. Thesis: <i>Multigene phylogeny of selected anamorphic ascomycetes</i></td></tr>
</table>

<h2>Research interests</h2>
<table class="kv">
<tr><td>Fungal systematics and phylogeny</td><td>Species delimitation with multigene and marker-based phylogenies, notably the
  ApMat marker for the <i>Colletotrichum gloeosporioides</i> species complex; description of new fungal species.</td></tr>
<tr><td>Marine and deep-sea microbiology</td><td>Bacterial, fungal and yeast communities of the oxygen-minimum zones of the Arabian
  Sea and the Bay of Bengal, abyssal sediments of the Indian Ocean, mangroves and coastal waters, by culture and amplicon sequencing.</td></tr>
<tr><td>Tarball microbiology</td><td>Microbial communities of tarballs on the beaches of Goa, including potentially pathogenic
  <i>Vibrio</i> and bacterial consortia that degrade petroleum hydrocarbons.</td></tr>
<tr><td>Open science</td><td>Diamond open-access publishing in mycology; free web resources for ITS-based identification of fungi.</td></tr>
</table>

<h2>Research metrics</h2>
<div class="stats">
  <div><b>{len(works)}</b><span>publications</span></div>
  <div><b>4,593</b><span>citations (Google Scholar)</span></div>
  <div><b>24</b><span>h-index (Google Scholar)</span></div>
  <div><b>{format(author["cited_by_count"], ",")}</b><span>citations (OpenAlex)</span></div>
  <div><b>{author["summary_stats"]["h_index"]}</b><span>h-index (OpenAlex)</span></div>
</div>
<p class="note">Google Scholar figures as of 6 December 2026; OpenAlex figures as of {today.day} {today.strftime("%B %Y")}.</p>

<h2>Teaching, training and mentoring</h2>
<p>Trains students, researchers and early-career scientists in fungal identification and taxonomy, DNA barcoding,
molecular phylogenetic analysis and scientific writing, through workshops, hands-on skill-development programmes and
outreach. Mentors students and early-career researchers in research planning, molecular and phylogenetic analysis,
taxonomy and scientific writing.</p>

<h2>Most-cited papers as first or corresponding author</h2>
<ol class="feat">{feat}</ol>

<h2 style="break-before: page">Publications</h2>
<p class="note">Reverse chronological order within each section. Citation counts from OpenAlex.</p>
{"".join(sections)}

</body></html>"""
    out_html = os.path.splitext(out_pdf)[0] + ".html"
    open(out_html, "w", encoding="utf-8").write(doc)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--allow-file-access-from-files", "--print-to-pdf=" + out_pdf, "file:///" + out_html.replace("\\", "/")],
                   check=True, capture_output=True)
    os.remove(out_html)  # keep only the PDF
    print(out_pdf, n, "publications")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "Documents", "Belle-Shenoy-CV.pdf"))
