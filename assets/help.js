/* Help chat (user, 11 Dec 2026: "add the help chat to belleshenoy.in"). Free and self-contained: a question is
   matched by keywords against the answers below (taken from this site's own text), in the browser. Nothing is sent
   anywhere and nothing is stored. To add or correct an answer, edit FAQ below and push.
   Each entry: id, q (the question), keys (other words people use), a (HTML). */
(function () {
  var EMAIL = "shenoynio@gmail.com";
  var mail = '<a href="mailto:' + EMAIL + '">' + EMAIL + '</a>';
  var FAQ = [
    { id: "contact", q: "How can I contact Dr Shenoy?",
      keys: "contact email mail phone mobile call reach write address office talk",
      a: "Email " + mail + " or call +91 97631 58247. Postal address: CSIR-National Institute of Oceanography, Regional Centre Visakhapatnam, " +
         "177/1, Opposite Radisson Blu Resort, Rushikonda, Visakhapatnam 530054, Andhra Pradesh, India. See <a href=\"#contact\">Contact</a>." },
    { id: "supervision", q: "Can I join Dr Shenoy as a student or researcher?",
      keys: "student phd masters msc project internship intern dissertation supervision supervisor guide guidance join lab opening vacancy postdoc fellowship work with under",
      a: "Enquiries about research supervision are welcome. Dr Shenoy guides students and early-career researchers from first research plan to publication. " +
         "Email " + mail + " with a brief note on your research interests. See <a href=\"#mentoring\">Students &amp; collaborators</a>." },
    { id: "collab", q: "Is Dr Shenoy open to collaboration?",
      keys: "collaboration collaborate collaborator joint project partner partnership proposal together fungi marine diversity",
      a: "Yes, collaboration on fungal diversity, systematics and evolution is welcome. Write to " + mail + " with a short note on the idea. See <a href=\"#contact\">Contact</a>." },
    { id: "workshop", q: "Does Dr Shenoy run workshops or training?",
      keys: "workshop workshops training course teach teaching lecture talk invited hands-on programme outreach barcoding phylogenetics writing",
      a: "Yes: workshops, hands-on programmes and outreach on fungal identification and taxonomy, DNA barcoding, molecular phylogenetic analysis and scientific writing. " +
         "To invite Dr Shenoy, email " + mail + ". See <a href=\"#teaching\">Teaching &amp; training</a>." },
    { id: "research", q: "What are Dr Shenoy's research areas?",
      keys: "research areas interests topics field speciality specialisation fungi marine deep sea mangroves tarballs colletotrichum",
      a: "Fungal systematics and phylogeny (e.g. the ApMat marker in the <i>Colletotrichum gloeosporioides</i> species complex), marine and deep-sea microbiology " +
         "(oxygen-minimum zones, abyssal sediments, mangroves), microbes of tarballs on Goa beaches (including <i>Vibrio</i>), and open science. See <a href=\"#research\">Research</a>." },
    { id: "pubs", q: "Where can I find Dr Shenoy's publications?",
      keys: "publications papers articles list citations cited h-index openalex orcid google scholar pdf download read",
      a: "See <a href=\"#publications\">Publications</a>: the list can be searched and filtered by year, and open-access papers are marked. " +
         "It is updated weekly from OpenAlex. For a paper you cannot access, email " + mail + "." },
    { id: "cv", q: "Is a CV available?",
      keys: "cv resume biodata bio biography profile career",
      a: "The <a href=\"#about\">About</a> section gives a summary, and the <a href=\"https://www.nio.res.in/profile/1285/dr-belle-damodara-shenoy\" target=\"_blank\" rel=\"noopener\">CSIR-NIO profile</a> has institutional details. " +
         "For a full CV, email " + mail + "." },
    { id: "position", q: "Where does Dr Shenoy work?",
      keys: "position job designation institute institution affiliation nio csir scientist visakhapatnam vizag work based located",
      a: "Scientist F at CSIR-National Institute of Oceanography, Regional Centre Visakhapatnam, India. PhD from The University of Hong Kong (2007)." },
    { id: "mycoasia", q: "How do I submit a manuscript to MycoAsia?",
      keys: "mycoasia journal submit submission manuscript paper publish editor chief review apc fee",
      a: "Dr Shenoy is Editor-in-Chief of MycoAsia – Journal of Modern Mycology, a diamond open-access journal: no charges for authors or readers. " +
         "Submit at <a href=\"https://www.mycoasia.in\" target=\"_blank\" rel=\"noopener\">www.mycoasia.in</a>; journal details at <a href=\"https://www.mycoasia.org\" target=\"_blank\" rel=\"noopener\">www.mycoasia.org</a>. " +
         "For a manuscript already submitted, email contact@mycoasia.org with its number." },
    { id: "fungusguru", q: "What is FungusGuru?",
      keys: "fungusguru fungus guru ai platform website tool identify identification its dna sequence question",
      a: "A free AI knowledge platform on fungi created by Dr Shenoy, a MycoAsia initiative: cited answers on taxonomy, nomenclature, ecology, cultivation and medical mycology, " +
         "and ITS DNA identification with trees. Visit <a href=\"https://www.fungusguru.com\" target=\"_blank\" rel=\"noopener\">www.fungusguru.com</a>." },
    { id: "identify", q: "Can you identify my fungus or mushroom?",
      keys: "identify identification mushroom fungus photo picture specimen sample sequence what species name edible poisonous",
      a: "Try <a href=\"https://www.fungusguru.com\" target=\"_blank\" rel=\"noopener\">FungusGuru</a>: compare a photo, or paste an ITS DNA sequence for identification against type material. " +
         "Never decide whether a wild mushroom is safe to eat from a website or photo." },
    { id: "orcid", q: "What are Dr Shenoy's ORCID and other profiles?",
      keys: "orcid openalex profile id identifier scholar researchgate links",
      a: "The ORCID iD, OpenAlex record and CSIR-NIO profile are linked in the <a href=\"#contact\">Contact</a> section and at the top of the page." }
  ];
  var STARTERS = ["supervision", "contact", "workshop", "pubs"];

  var STOP = ("a an the and or of to in on for with is are am be was were do does did i my me we our you your it this that can how what " +
    "when where which who why will would should could please kindly there their them have has had if as at by from about any get not no yes so " +
    "than then just also sir madam dear hi hello dr shenoy belle damodara he his him").split(" ");
  function stem(w) {
    var sufs = ["ings", "ing", "ies", "ied", "es", "ed", "s"];
    for (var i = 0; i < sufs.length; i++) {
      var s = sufs[i];
      if (w.length > s.length + 2 && w.slice(-s.length) === s) return w.slice(0, -s.length) + (s === "ies" || s === "ied" ? "y" : "");
    }
    return w;
  }
  function words(t) {
    var out = {};
    ((t || "").toLowerCase().match(/[a-z0-9]+/g) || []).forEach(function (w) {
      if (STOP.indexOf(w) < 0 && w.length > 1) out[stem(w)] = 1;
    });
    return out;
  }
  var DF = {};
  FAQ.forEach(function (e) {
    e._q = words(e.q); e._k = words(e.keys);
    Object.keys(Object.assign({}, e._q, e._k)).forEach(function (w) { DF[w] = (DF[w] || 0) + 1; });
  });
  function weight(w) { return Math.log((FAQ.length + 1) / (DF[w] || 1)) / Math.log(FAQ.length + 1); }
  function match(text) {
    var ws = Object.keys(words(text));
    if (!ws.length) return [];
    var known = ws.filter(function (w) { return DF[w]; }).length, out = [];
    FAQ.forEach(function (e) {
      var hq = 0, hk = 0;
      ws.forEach(function (w) { if (e._q[w]) hq += weight(w); else if (e._k[w]) hk += weight(w); });
      var score = (2 * hq + 1.5 * hk) / (known + 1.5);
      if (score) out.push([score, e]);
    });
    return out.sort(function (a, b) { return b[0] - a[0]; });
  }
  var MIN = 0.45;
  function byId(id) { return FAQ.filter(function (e) { return e.id === id; })[0]; }

  var lastQ = "";
  var dock = document.createElement("div");
  dock.className = "help-dock";
  dock.innerHTML = '<button type="button" class="help-open" aria-controls="help-box" aria-expanded="false">' +
    '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg>' +
    '<span>Questions?</span></button>';
  var box = document.createElement("section");
  box.id = "help-box"; box.className = "help-box"; box.hidden = true; box.setAttribute("aria-label", "Help chat");
  box.innerHTML =
    '<div class="help-head"><b>Questions? Ask here</b><button type="button" class="help-x" aria-label="Close help">&times;</button></div>' +
    '<div class="help-log" aria-live="polite"><div class="help-msg bot">Hello! I can answer common questions about ' +
    'Dr Shenoy\'s research, publications, student supervision, workshops and contact details. Type a question or choose one below.</div></div>' +
    '<div class="help-chips"></div>' +
    '<form class="help-form" autocomplete="off"><input type="text" name="q" maxlength="500" placeholder="Type your question…" ' +
    'aria-label="Your question" required><button>Ask</button></form>' +
    '<div class="help-foot">Or write directly: <a href="mailto:' + EMAIL + '">' + EMAIL + '</a></div>';
  document.body.appendChild(dock);
  document.body.appendChild(box);
  var openBtn = dock.querySelector(".help-open"), log = box.querySelector(".help-log"),
      chips = box.querySelector(".help-chips"), form = box.querySelector(".help-form");

  function add(cls, text) {
    var d = document.createElement("div");
    d.className = "help-msg " + cls;
    d.textContent = text;
    log.appendChild(d); log.scrollTop = log.scrollHeight;
    return d;
  }
  function setChips(list) {
    chips.textContent = "";
    list.forEach(function (e) {
      var b = document.createElement("button");
      b.type = "button"; b.textContent = e.q;
      b.onclick = function () { ask(e.q, e.id); };
      chips.appendChild(b);
    });
  }
  function ask(text, fid) {
    lastQ = text;
    add("me", text);
    var entry = fid && byId(fid), ranked = entry ? [] : match(text), d = add("bot", "");
    if (!entry && ranked.length && ranked[0][0] >= MIN) entry = ranked[0][1];
    if (entry) {
      // the answer is this site's own help text above, not anything typed by a visitor
      d.innerHTML = (fid ? "" : '<p class="help-q"></p>') + entry.a;
      if (!fid) d.querySelector(".help-q").textContent = entry.q;
      d.querySelectorAll('a[href^="#"]').forEach(function (a) { a.addEventListener("click", function () { open(false); }); });
      setChips(ranked.slice(1, 4).filter(function (r) { return r[0] >= MIN * 0.6 && r[1] !== entry; }).map(function (r) { return r[1]; }));
    } else {
      d.textContent = "Sorry, I don't have an answer for that. " + (ranked.length ? "Is it one of these? Otherwise, " : "");
      var a = document.createElement("a");
      a.href = "mailto:" + EMAIL + "?subject=" + encodeURIComponent("Question from belleshenoy.in") + "&body=" + encodeURIComponent(lastQ);
      a.textContent = "email your question to Dr Shenoy";
      d.appendChild(a);
      d.appendChild(document.createTextNode("."));
      setChips(ranked.slice(0, 3).map(function (r) { return r[1]; }));
    }
    log.scrollTop = log.scrollHeight;
  }
  function open(on) {
    box.hidden = !on;
    openBtn.setAttribute("aria-expanded", on);
    if (on) { form.elements.q.focus(); if (!chips.children.length) setChips(STARTERS.map(byId)); }
  }
  openBtn.onclick = function () { open(box.hidden); };
  box.querySelector(".help-x").onclick = function () { open(false); openBtn.focus(); };
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !box.hidden) open(false); });
  form.onsubmit = function (e) {
    e.preventDefault();
    var t = form.elements.q.value.trim();
    if (!t) return;
    form.elements.q.value = "";
    ask(t);
  };
})();
