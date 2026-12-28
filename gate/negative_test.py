# -*- coding: utf-8 -*-
"""Proof the gate rejects: (1) a template page with invented claims, (2) a near-duplicate,
(3) a fluent page that says nothing checkable."""
import json, sys, importlib.util, re, html
spec = importlib.util.spec_from_file_location("check", "gate/check.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def run(tag, spec_dict, html_src, others):
    open("/tmp/%s.json"%tag,"w",encoding="utf-8").write(json.dumps(spec_dict, ensure_ascii=False))
    open("/tmp/%s.html"%tag,"w",encoding="utf-8").write(html_src)
    r = m.check(tag, "/tmp/%s.json"%tag, "/tmp/%s.html"%tag, others)
    print(f"\n== {tag}: {r['verdict']} score={r['score']} concrete={r['concrete']} similarity={r['similarity']}")
    for f in r["fails"]: print("   FAIL:", f)
    return r["verdict"] == "REJECT"

base_spec = {"slug":"x","title":"تصميم مواقع في المنيا | شركة تعمل بجودة","description":"نقدم حلولاً متكاملة لتطوير المواقع والمتاجر الإلكترونية في المنيا بأعلى جودة وأفضل الأسعار، ونساعدك على النمو.","city":"المنيا","links":[["/a","x"],["/b","y"]],"faq_expected":True,"claims":[]}

# 1 template page with invented claims (what is live on his sites today)
bad1 = """<html><head><title>افضل شركة تصميم مواقع</title></head><body>
<h1>افضل شركة تصميم مواقع</h1><h1>شركة رقم 1 في مصر</h1>
<p>افضل شركة تصميم مواقع في المنيا، نتائج مضمونة، 4.9 (127 تقييم) وأكثر من 500 مشروع و10 سنوات خبرة.</p>
<p>نربط هذه الخطوة بهدفك التجاري ونبقي القرارات قابلة للفهم والقياس.</p>
<p>نربط هذه الخطوة بهدفك التجاري ونبقي القرارات قابلة للفهم والقياس.</p>
<p>قريبًا.</p></body></html>"""

# 3 fluent page that says nothing checkable
generic = """<html><head><title>تصميم مواقع في المنيا | شركة تعمل بجودة</title>
<link rel="canonical" href="https://example.com/x">
<script type="application/ld+json">{"@type":"ProfessionalService","name":"X"}</script>
<script type="application/ld+json">{"@type":"Service","name":"X"}</script>
<script type="application/ld+json">{"@type":"FAQPage","mainEntity":[]}</script></head><body>
<h1>تصميم مواقع في المنيا</h1>
<p>نحن شركة متخصصة في تصميم المواقع في المنيا، نقدم حلولاً متكاملة تلبي احتياجاتك وتناسب طموحاتك، ونعمل دائماً على تقديم أفضل الخدمات لعملائنا الكرام في كل مكان.</p>
<p>فريق من الخبراء يعمل على فهم احتياجاتك وتقديم حلول مبتكرة تساعدك على النمو والتميز في سوق تنافسي، مع اهتمام بالتفاصيل وبأعلى جودة ممكنة في كل مرحلة من مراحل العمل.</p>
<p>نساعدك على النجاح من خلال رؤية واضحة وخطة عمل مدروسة، ونضع بين يديك خبرتنا الواسعة في مجال التسويق الرقمي والتصميم والتطوير لنحو مستقبل أفضل لنشاطك التجاري.</p>
<p>في عالمنا الرقمي السريع، وجودك على الإنترنت ضروري، ولذلك نحرص على أن تكون تجربتك معنا تجربة فريدة تبدأ من أول تواصل وتستمر بعد التسليم بمتابعة مستمرة ودعم لا ينتهي.</p>
<p>نعمل في المنيا ومع كل الأنشطة، ونسعى دائماً لأن نكون الخيار الأول لكل من يبحث عن تصميم مواقع في المنيا أو في أي مكان آخر، لأن رضا العميل هو هدفنا الأساسي ونجاحه هو نجاحنا.</p>
<p>تواصل معنا على واتساب أو الإيميل وسنسعد بخدمتك، ونعدك بتجربة متميزة وحلول ذكية تلبي كل توقعاتك وتتجاوزها، لأننا نهتم بالتفاصيل ونؤمن بأن الجودة هي الطريق الوحيد للنجاح المستمر.</p>
<p>خدماتنا متميزة وأسعارنا منافسة وفريقنا محترف، والمنيا تستحق الأفضل، ونحن هنا لنقدم لك أفضل النتائج وأعلى جودة وأسرع تنفيذ مع متابعة كاملة بعد التسليم.</p>
<p>لا تتردد في التواصل معنا الآن، فنحن ننتظرك بشغف لبدء مشروعك القادم وتحويل فكرتك إلى واقع رقمي ناجح بإذن الله، ونضمن لك الرضا التام.</p>
</body></html>"""

hub_body = m.text_of(open("site/index.html",encoding="utf-8").read())
others = {"hub": hub_body}
ok1 = run("bad1", base_spec, bad1, others)

# 2 near-duplicate: the hub with the place name swapped
dup_spec = dict(base_spec); dup_spec["slug"]="dup"; dup_spec["links"]=[["/ar/services/web-design/egypt","x"],["/ar/services/web-design/sohag","y"]]
dup_spec["title"]="شركة تصميم مواقع في المنيا | EhabGM"; dup_spec["city"]="المنيا"
dup_html = open("site/index.html",encoding="utf-8").read().replace("في مصر","في المنيا")
ok2 = run("dup", dup_spec, dup_html, others)

# 3 generic
gen_spec = dict(base_spec); gen_spec["slug"]="generic"
gen_spec["links"]=[["/ar/services/web-design/egypt","x"],["/ar/services/web-design/sohag","y"]]
gen_spec["faq_expected"]=False
gen_html = generic.replace('<h1>', '<p><a href="/ar/services/web-design/egypt">x</a> <a href="/ar/services/web-design/sohag">y</a></p><h1>',1)
ok3 = run("generic", gen_spec, gen_html, {"hub": hub_body})
ok_all = ok1 and ok2 and ok3
print("\nNEGATIVE SUITE:", "all rejected" if ok_all else "a bad page passed")

# --- canonical violations ---
print("\n--- canonical checks ---")
hub_html = open("site/index.html", encoding="utf-8").read()
cases = {
 "founded_2016": hub_html.replace("<h1>", "<p>EhabGM شركة منذ 2016 وخبرة 10 سنوات.</p><h1>", 1),
 "wrong_phone": hub_html.replace("واتساب: 01022679250", "واتساب: 01000000000", 1),
 "dead_sameas": hub_html.replace('"sameAs": [', '"sameAs": ["https://www.ehabgm.com", ', 1),
}
allspec = json.load(open("specs/hub.json", encoding="utf-8"))
for tag, src in cases.items():
    open("/tmp/%s.html"%tag,"w",encoding="utf-8").write(src)
    open("/tmp/%s.json"%tag,"w",encoding="utf-8").write(json.dumps(allspec, ensure_ascii=False))
    r = m.check(tag, "/tmp/%s.json"%tag, "/tmp/%s.html"%tag, {})
    print(f"{tag}: {r['verdict']}")
    for f in r["fails"][:4]: print("   FAIL:", f)

# --- wording: credential claim fails, campaign wording passes ---
print("\n--- wording checks ---")
base = open("site/index.html", encoding="utf-8").read()
sp = json.load(open("specs/hub.json", encoding="utf-8"))
def run_case(tag, src, spec):
    open("/tmp/%s.html"%tag,"w",encoding="utf-8").write(src)
    open("/tmp/%s.json"%tag,"w",encoding="utf-8").write(json.dumps(spec, ensure_ascii=False))
    r = m.check(tag, "/tmp/%s.json"%tag, "/tmp/%s.html"%tag, {})
    print(f"{tag}: {r['verdict']}")
    for f in r["fails"][:3]: print("   FAIL:", f)
    return r["verdict"]
v1 = run_case("partner_badge", base.replace("ندير حملات على Google", "Google Partner — ندير حملات على Google", 1), sp)
v2 = run_case("certified_ar", base.replace("ندير حملات على Google", "شريك معتمد من جوجل — ندير حملات على Google", 1), sp)
v3 = run_case("campaign_wording", base.replace("ندير حملات على Google وMeta وTikTok", "ندير حملات إعلانية على جوجل وفيسبوك وإنستجرام وتيك توك", 1), sp)
print("\nWORDING SUITE:", "correct" if (v1=="REJECT" and v2=="REJECT" and v3=="PASS") else "WRONG")
