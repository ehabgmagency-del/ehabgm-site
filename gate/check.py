# -*- coding: utf-8 -*-
"""Quality gate for EhabGM pages. Rejects its own output."""
import json, re, sys, glob, html, os

FORBIDDEN = [
    (r"أفضل شركة", "superlative claim"),
    (r"الأول في|الأولى في|رقم\s*1|رقم واحد", "ranking claim"),
    (r"مضمون|مضمونة|نتائج مضمونة", "guarantee claim"),
    (r"ملايين", "unverifiable scale claim"),
    (r"\(\s*\d+\s*تقييم", "invented review count"),
    (r"\+?\s*\d+\s*(عميل|مشروع)\b", "unverified client/project count"),
    (r"قريبًا|تحت التطوير|لوريم|Lorem", "placeholder"),
    (r"—", "em dash"),
]
LEDGER = json.load(open("claims.json", encoding="utf-8")) if os.path.exists("claims.json") else []
CANON = json.load(open("canonical.json", encoding="utf-8"))["facts"] if os.path.exists("canonical.json") else {}
ALLOWED_PHONES = set()
ALLOWED_SAMEAS = set()
UNKNOWN_PATTERNS = []
if CANON:
    for k in ("phone_primary", "phones_printing", "phones_all"):
        v = CANON.get(k, {}).get("value")
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict): ALLOWED_PHONES.add(item.get("number"))
                else: ALLOWED_PHONES.add(item)
        elif v: ALLOWED_PHONES.add(v)
    for k in ("live_properties", "social_handles"):
        ALLOWED_SAMEAS.update(CANON.get(k, {}).get("value") or [])
    ALLOWED_SAMEAS.add(CANON.get("android_app", {}).get("source", ""))
    for k, f in CANON.items():
        if not isinstance(f, dict): continue
        if f.get("status") != "unknown": continue
        for c in f.get("candidates") or []:
            c = str(c)
            if re.fullmatch(r"\d{4}", c):
                UNKNOWN_PATTERNS.append((r"\b%s\b" % c, f"{k} is unknown ({c})"))
            elif re.fullmatch(r"\d+", c):
                UNKNOWN_PATTERNS.append((r"\b%s\s*(سنوات|سنة|عميل|مشروع|عميلاً)" % c, f"{k} is unknown ({c})"))
PARTNER_PATTERNS = [
 (r"Google\s*Partner|شريك\s*جوجل|معتمد(?:ين)?\s*من\s*جوجل|Google\s*Certified", "certification claim: Google Partner"),
 (r"Meta\s*(?:Business\s*)?Partner|Facebook\s*Partner|شريك\s*(?:ميتا|فيسبوك)|معتمد(?:ين)?\s*من\s*(?:ميتا|فيسبوك)", "certification claim: Meta Business Partner"),
 (r"TikTok\s*(?:for\s*Business\s*)?Partner|شريك\s*تيك\s*توك", "certification claim: TikTok for Business Partner"),
 (r"YouTube\s*Partner|شريك\s*يوتيوب", "certification claim: YouTube Partner"),
 (r"شريك\s*معتمد|شريك\s*رسمي|Official\s*Partner", "certification claim: official partner"),
 (r"ضمان\s*استرداد|استرداد\s*كامل|ضمان\s*استرجاع", "refund guarantee claim"),
]
NEGATIONS = ("بدون", "بلا", "دون", "من غير", "no ", "without")
PROVIDER = r"(Google|جوجل|Meta|ميتا|Facebook|فيسبوك|TikTok|تيك\s*توك|YouTube|يوتيوب)"
CREDENTIAL = [
 (r"\bPartner\b", "credential wording: 'Partner'"),
 (r"\bpartners?\b", "credential wording: 'partner'"),
 (r"معتمد(?:ة|ين|ون)?", "credential wording: 'معتمد'"),
 (r"\bCertified\b|\bcertification\b", "credential wording: 'certified'"),
 (r"شهادة\s*(?:معتمدة|رسمية)|اعتماد\s*رسمي|بادج|badge", "credential wording: certification/badge"),
]
EMAIL_RE = re.compile(r"[\w.\-]+@[\w.\-]+\.\w+")
PHONE_RE = re.compile(r"(?:\+20|0020|0)1[0-9](?:[\s\-]?[0-9]){8}")
CONFIRMED = [e["claim"] for e in LEDGER if e.get("status") == "confirmed"]
BLOCKED = [e for e in LEDGER if e.get("status") in ("rejected", "on-site-only", "excluded")]
PRICE_RE = re.compile(r"\d[\d,\.]*\s*(جنيه|ج\.م|EGP|دولار)")
FILLER = ["نربط هذه الخطوة","حلول مبتكرة","نساعدك على النجاح","نقدم أفضل الخدمات","بأعلى جودة",
 "فريق من الخبراء","نهتم بالتفاصيل","خبرة واسعة","حلول متكاملة","نسعى دائماً","نسعى دائمًا",
 "في عالمنا الرقمي","في عصر التكنولوجيا","رؤية واضحة","نضع بين يديك","بما يتناسب مع احتياجاتك",
 "نحو مستقبل","تجربة فريدة","أفضل النتائج","خدمات متميزة","حلول ذكية"]
CONCRETE = re.compile(r"(\d+\s*(يوم|أسبوع|ساعة|جنيه|صفحة|شهر)|Google Play|واتساب|جوجل|فيسبوك|دومين|استضافة|بوابة دفع|الدفع عند الاستلام|السجل التجاري|لوحة التحكم|لينك تجريبي|جوجل للأعمال|Google|Meta|Shopify|WooCommerce|WordPress)")
STOP = set("من في على إلى عن مع أن إن ما لا هو هي ده دي اللي اللي".split())

def text_of(html_src):
    # page chrome (header, call-to-action block, footer) is shared UI, not content
    html_src = re.sub(r"<header.*?</header>", " ", html_src, flags=re.S)
    html_src = re.sub(r'<div class="cta">.*?</div>\s*</div>', " ", html_src, flags=re.S)
    html_src = re.sub(r"<footer.*?</footer>", " ", html_src, flags=re.S)
    body = re.sub(r"<script.*?</script>", " ", html_src, flags=re.S)
    body = re.sub(r"<style.*?</style>", " ", body, flags=re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    return html.unescape(re.sub(r"\s+", " ", body)).strip()

def shingles(words, k=5):
    return {" ".join(words[i:i+k]) for i in range(len(words)-k+1)}

def similarity(a_words, b_words, k=5):
    A, B = shingles(a_words, k), shingles(b_words, k)
    if not A or not B: return 0.0
    return len(A & B) / len(A | B)

def sentences(t):
    return [s.strip() for s in re.split(r"[.!؟?\n]+", t) if len(s.strip()) > 25]

def check(name, spec_path, html_path, others):
    spec = json.load(open(spec_path, encoding="utf-8"))
    src = open(html_path, encoding="utf-8").read()
    body = text_of(src)
    fails, warns, score = [], [], 0
    def hard(cond, msg):
        if cond: fails.append(msg)

    title = spec["title"]; desc = spec["description"]
    hard(not (20 <= len(title) <= 65), f"title length {len(title)} (need 20-65)")
    hard(not (70 <= len(desc) <= 165), f"description length {len(desc)} (need 70-165)")
    hard(src.count("<h1") != 1, "must have exactly one h1")
    hard('rel="canonical"' not in src, "missing canonical")

    # structured data
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, flags=re.S)
    types = []
    for b in blocks:
        try:
            o = json.loads(b)
            types.append(o.get("@type"))
        except Exception:
            fails.append("invalid JSON-LD block")
    hard(len(blocks) < 3, f"JSON-LD blocks {len(blocks)} (need 3+)")
    hard(not any(t in ("ProfessionalService", "LocalBusiness", "Organization") for t in types), "missing business schema")
    hard("FAQPage" not in types and spec.get("faq_expected", True), "missing FAQPage schema")

    # internal links
    internal = [h for h, _ in spec.get("links", [])]
    hard(len(internal) < 2, "fewer than 2 internal links")
    for h in internal:
        hard('href="%s"' % h not in src, f"internal link {h} not in html")

    # contact + trust
    hard("wa.me/" not in src and "mailto:" not in src, "no contact channel")

    # length and uniqueness
    words = [w for w in re.split(r"\s+", body) if w]
    hard(len(words) < 450, f"only {len(words)} words (need 450+)")
    ss = sentences(body)
    seen = {}
    for s in ss:
        key = s[:80]
        if key in seen and len(s) > 40:
            fails.append("sentence repeated on the page: " + s[:40] + "...")
        seen[key] = 1
    # boilerplate against the other pages
    for other_name, other_body in others.items():
        if other_name == name: continue
        oset = set(sentences(other_body))
        shared = [s for s in ss if len(s) > 60 and s in oset]
        if len(shared) > 1:
            fails.append(f"{len(shared)} long sentences also on {other_name} (boilerplate)")

    # claims
    for pat, why in FORBIDDEN:
        m = re.search(pat, body)
        if m: fails.append(f"{why}: '{m.group(0)}'")
    for pat, why in PARTNER_PATTERNS:
        for m in re.finditer(pat, body, flags=re.I):
            before = body[max(0, m.start()-30):m.start()]
            if any(n in before for n in NEGATIONS):
                continue
            fails.append(f"{why}: '{m.group(0)}'")
            break
    for pat, why in CREDENTIAL:
        for m in re.finditer(pat, body, flags=re.I):
            ctx = body[max(0, m.start()-60):m.end()+60]
            if any(n in body[max(0, m.start()-30):m.start()] for n in NEGATIONS):
                continue
            if re.search(PROVIDER, ctx, flags=re.I) or why.endswith("certification/badge"):
                fails.append(f"{why} near a provider name: '{ctx.strip()[:70]}'")
                break
    # "guaranteed results" only when not negated
    for m in re.finditer(r"نتائج\s*مضمونة", body):
        before = body[max(0, m.start()-30):m.start()]
        if any(n in before for n in NEGATIONS):
            continue
        fails.append("guaranteed-results claim: 'نتائج مضمونة'")
        break
    for m in re.finditer(r"(\d+)\s*(?:سنة|سنوات|عام|عامًا|years?)", body):
        n = m.group(1)
        ctx = body[max(0, m.start()-25):m.end()+18]
        if ("خبرة" in ctx or "experience" in ctx) and n != CANON.get("years_experience", {}).get("value"):
            fails.append(f"experience figure {n} contradicts canonical.json ({CANON.get('years_experience',{}).get('value')})")
        if n in ("2016", "2019") and "خبرة" not in ctx:
            fails.append(f"founding-year claim {n} contradicts canonical.json (2011)")
    for pat, why in UNKNOWN_PATTERNS:
        m = re.search(pat, body)
        if m: fails.append(f"states a fact marked unknown in canonical.json: '{m.group(0)}' ({why})")
    for m in EMAIL_RE.finditer(body):
        fails.append(f"email not in the canonical file: '{m.group(0)}' (official email is unknown)")
    allowed_local = {re.sub(r"[^\d]", "", p)[-10:].rjust(11, "0") if not p.startswith("+20") else "0" + re.sub(r"[^\d]", "", p)[2:] for p in ALLOWED_PHONES}
    allowed_local = {("0" + re.sub(r"[^\d]", "", p)[2:]) if p.startswith("+20") else re.sub(r"[^\d]", "", p) for p in ALLOWED_PHONES}
    for m in PHONE_RE.finditer(body):
        d = re.sub(r"[^\d]", "", m.group(0))
        if d.startswith("0020"): d = "0" + d[4:]
        elif d.startswith("20") and len(d) == 12: d = "0" + d[2:]
        if d not in allowed_local:
            fails.append(f"phone not in canonical.json: '{m.group(0)}'")
    for blk in blocks:
        try: o = json.loads(blk)
        except Exception: continue
        for url in (o.get("sameAs") or []):
            if url not in ALLOWED_SAMEAS:
                fails.append(f"sameAs points outside the canonical live properties: {url}")
    for e in BLOCKED:
        if e["claim"] and e["claim"] in body:
            fails.append(f"uses a {e['status']} claim: '{e['claim']}' ({e['source'][:60]})")
    for m in PRICE_RE.finditer(body):
        if not any(c in m.group(0) or m.group(0) in c for c in CONFIRMED):
            fails.append(f"price not in the confirmed ledger: '{m.group(0)}'")
    claims = spec.get("claims", [])
    for m in PRICE_RE.finditer(body):
        frag = body[max(0, m.start()-40):m.end()+20]
        if not any(c.get("text", "") in frag for c in claims):
            warns.append(f"price without a recorded source: '{m.group(0)}'")
    hard(any(not c.get("source") for c in claims), "claim recorded without a source")

    # geo specificity
    city = spec.get("city")
    if city:
        n = body.count(city)
        hard(n < 4, f"city '{city}' mentioned {n} times (need 4+)")

    # near-duplicate against every other page (5-word shingles, Jaccard)
    my_words = [w for w in re.split(r"\s+", body) if w]
    sims = {}
    for other_name, other_body in others.items():
        if other_name == name: continue
        ow = [w for w in re.split(r"\s+", other_body) if w]
        sims[other_name] = round(similarity(my_words, ow), 3)
    for other_name, s in sims.items():
        hard(s > 0.35, f"near-duplicate of {other_name}: shingle similarity {s} (limit 0.35)")
    # paragraphs copied wholesale
    paras = [p.strip() for p in re.split(r"\n\s*\n|<p>", src) if len(p.strip()) > 120]
    for other_name, other_body in others.items():
        if other_name == name: continue
        for para in paras:
            pt = text_of(para)
            if len(pt) > 140 and pt in other_body:
                fails.append(f"paragraph reused verbatim from {other_name}")

    # says-nothing checks
    filler_hits = [f for f in FILLER if f in body]
    hard(len(filler_hits) >= 2, "filler phrases: " + ", ".join(filler_hits))
    concrete = CONCRETE.findall(body)
    density = 100.0 * len(concrete) / max(1, len(my_words))
    hard(len(concrete) < 12 or density < 2.5,
         f"too little concrete information: {len(concrete)} concrete details, {density:.1f} per 100 words (need 12+ and 2.5+)")
    # every section must carry at least one concrete detail
    for s in spec.get("sections", []):
        if s.get("faq"): continue
        sec_text = " ".join(s.get("p", [])) + " ".join(a+" "+bb for a,bb in s.get("list", []))
        if len(sec_text) > 120 and not CONCRETE.search(sec_text):
            fails.append("section says nothing checkable: " + s["h2"][:40])

    # scoring
    if len(words) >= 650: score += 20
    elif len(words) >= 450: score += 14
    if spec.get("city"):
        score += min(20, 5 * body.count(spec["city"]))
    else:
        score += 12
    if len(blocks) >= 4: score += 15
    elif len(blocks) >= 3: score += 10
    score += 10 if len(internal) >= 2 else 0
    score += 15 if len(re.findall(r"<h2", src)) >= 3 else 5
    score += 10 if ("wa.me/" in src or "mailto:" in src) else 0
    score += 10 if len(sentences(body)) >= 18 else 4
    score += 10 if claims else 0
    score += 10 if len(concrete) >= 20 and density >= 4 else (5 if len(concrete) >= 12 else 0)
    score = min(100, score)
    verdict = "PASS" if (not fails and score >= 75) else "REJECT"
    return {"page": spec["slug"], "verdict": verdict, "score": score,
            "words": len(words), "h2": len(re.findall(r"<h2", src)),
            "concrete": len(concrete), "concrete_density": round(density,1), "similarity": sims,
            "fails": fails, "warns": warns}

def main():
    SPECS = os.environ.get("SPECS_DIR", "specs")
    SITE = os.environ.get("SITE_DIR", "site")
    specs = sorted(glob.glob(SPECS + "/*.json"))
    pages = {}
    for sp in specs:
        name = os.path.basename(sp)[:-5]
        hp = f"{SITE}/index.html" if name == "hub" else f"{SITE}/{name}/index.html"
        pages[name] = text_of(open(hp, encoding="utf-8").read())
    results = []
    for sp in specs:
        name = os.path.basename(sp)[:-5]
        hp = f"{SITE}/index.html" if name == "hub" else f"{SITE}/{name}/index.html"
        results.append(check(name, sp, hp, pages))
    for r in results:
        print(f"\n== {r['page']}: {r['verdict']} score={r['score']} words={r['words']} h2={r['h2']}")
        print(f"   concrete details={r['concrete']} ({r['concrete_density']}/100 words) similarity={r['similarity']}")
        for f in r["fails"]: print("   FAIL:", f)
        for w in r["warns"]: print("   warn:", w)
    ok = all(r["verdict"] == "PASS" for r in results)
    print("\nGATE:", "PASS" if ok else "REJECT")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
