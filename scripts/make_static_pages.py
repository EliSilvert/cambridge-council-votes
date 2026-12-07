"""Build one plain HTML page per councillor (for search engines and direct links) and sitemap.xml.
Reads dashboard/data.json and dashboard/orders.json; writes dashboard/councillors/*.html and dashboard/sitemap.xml."""
import json, os, html, datetime
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, 'dashboard')
SITE = os.environ.get('SITE_URL', 'https://elisilvert.github.io/cambridge-council-votes/').lower().rstrip('/') + '/'
d = json.load(open(f'{D}/data.json')); orders = json.load(open(f'{D}/orders.json'))
P, C, VOTES = d['people'], d['cats'], d['votes']
e = html.escape
def fd(s): return datetime.date.fromisoformat(s).strftime('%b %-d, %Y')
CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#121417);--ink:light-dark(#111,#e9eaec);--mut:light-dark(#5f6368,#9aa0a6);--ln:light-dark(#dadce0,#33363b);--pl:light-dark(#f4f5f6,#1c1f23);--a:light-dark(#1f4e8c,#7aa7e6);--b:light-dark(#a8661c,#e0a256)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:680px;margin:0 auto;padding:24px 16px 60px}a{color:inherit;text-underline-offset:3px}
h1{font-size:clamp(28px,7vw,40px);line-height:1.1;margin:8px 0 10px}h2{font-size:21px;margin:30px 0 6px}
.cap{color:var(--mut);font-size:14px}.cta{display:inline-block;background:var(--ink);color:var(--bg);padding:11px 18px;border-radius:6px;font-weight:700;text-decoration:none;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:15px}th{text-align:left;font-size:13px;color:var(--mut);border-bottom:2px solid var(--ink);padding:6px 6px 6px 0}td{border-bottom:1px solid var(--ln);padding:8px 6px 8px 0;vertical-align:top}
td.n,th.n{text-align:right;white-space:nowrap}.a{color:var(--a)}.b{color:var(--b)}
.v{border-top:1px solid var(--ln);padding:12px 0}.v b.y,.v b.no{display:inline-block;min-width:2.6em}.v p{margin:2px 0}
details{border-top:1px solid var(--ln);padding:10px 0}summary{cursor:pointer;font-weight:700}"""

def vote_html(v, i):
    x = v['v'].get(str(i)); lab = {'y': 'Yes', 'n': 'No', 'p': 'Present', 'a': 'Absent'}[x]
    c = C[v['cat']] if v['cat'] else None
    side = ''
    if c and x in 'yn':
        s = v['yes'] if x == 'y' else ('B' if v['yes'] == 'A' else 'A')
        side = f' <span class="cap">(side {s}: {e(c[s])})</span>'
    return (f'<div class="v"><p class="cap">{fd(v["date"])} · {e(v["topic"] or (c["name"] if c else "Procedural / other"))}</p>'
            f'<p><b>{lab}</b> on: {e(v["head"] or v["title"][:160])}{side}</p>'
            f'<p class="cap">{"Passed" if v["passed"] else "Failed"} · <a href="{e(v["url"])}" rel="noopener">{e(v["item"])}, clerk record</a></p></div>')

os.makedirs(f'{D}/councillors', exist_ok=True)
urls = [SITE, SITE + 'explore.html']
for i, p in enumerate(P):
    mine = [v for v in VOTES if v['v'].get(str(i)) in ('y', 'n')]
    if not mine: continue
    name, slug = p['name'], p['slug']
    seen = set(); scored = []
    for v in mine:
        if not v['cat']: continue
        if v['group']:
            if v['group'] in seen: continue
            seen.add(v['group'])
        scored.append(v)
    rows = []
    for k, c in C.items():
        a = sum(1 for v in scored if v['cat'] == k and ((v['v'][str(i)] == 'y') == (v['yes'] == 'A')))
        n = sum(1 for v in scored if v['cat'] == k)
        if n: rows.append(f'<tr><td><b>{e(c["name"])}</b><br><span class="cap"><span class="a">A: {e(c["A"])}</span><br><span class="b">B: {e(c["B"])}</span></span></td><td class="n a">{a}</td><td class="n b">{n-a}</td></tr>')
    maj = sum(1 for v in mine if (v['v'][str(i)] == 'y') == v['passed']) / len(mine)
    dec = [v for v in mine if i in v['decisive']]; dis = [v for v in mine if i in v['minority']]
    nord = sum(1 for o in orders if i in o[3])
    key = sorted({v['id']: v for v in dec + dis}.values(), key=lambda v: v['date'], reverse=True)[:12]
    byc = ''.join(f'<details><summary>{e(c["name"])} ({sum(1 for v in mine if v["cat"]==k)} votes)</summary>' + ''.join(vote_html(v, i) for v in sorted(mine, key=lambda v: v['date'], reverse=True) if v['cat'] == k) + '</details>'
                  for k, c in C.items() if any(v['cat'] == k for v in mine))
    years = f'{p["first"][:4]}–{"present" if p["current"] else p["lastVote"][:4]}'
    desc = f'How {name} voted on {len(mine)} contested Cambridge City Council votes ({years}): housing, bike lanes, policing, climate and more. From official City Clerk records.'
    url = f'{SITE}councillors/{slug}.html'; urls.append(url)
    ld = json.dumps({"@context": "https://schema.org", "@type": "ProfilePage", "url": url, "dateModified": d['generated'],
                     "mainEntity": {"@type": "Person", "name": name, "jobTitle": "City Councillor" if p['current'] else "Former City Councillor",
                                    "worksFor": {"@type": "GovernmentOrganization", "name": "Cambridge City Council", "address": "Cambridge, MA"}}})
    page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)} voting record | Cambridge City Council</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="profile"><meta property="og:title" content="{e(name)}: Cambridge City Council voting record"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}og.png"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld}</script>
<style>{CSS}</style><script src="../analytics.js" defer></script></head><body><main>
<p class="cap"><a href="../">Cambridge City Council votes</a> › Councillors</p>
<h1>{e(name)}: voting record</h1>
<p>{"Cambridge City Councillor" if p["current"] else "Former Cambridge City Councillor"}. Votes shown: {years}. This page covers the {len(mine)} council votes since 2022 where members disagreed (at least one no or present vote) and {e(p["last"])} voted yes or no.</p>
<a class="cta" href="../">See how your views compare with {e(p["last"])} →</a>
<h2>At a glance</h2>
<table><tbody><tr><td>Voted with the winning side</td><td class="n">{round(maj*100)}%</td></tr><tr><td>Votes decided by one where {e(p["last"])} was on the winning side</td><td class="n">{len(dec)}</td></tr><tr><td>Votes as one of only one or two dissenters</td><td class="n">{len(dis)}</td></tr><tr><td>Policy orders sponsored or co-sponsored</td><td class="n">{nord}</td></tr></tbody></table>
<h2>Where {e(p["last"])} stands, by issue</h2>
<p class="cap">Each contested vote was assigned an issue and the side a yes vote supported. Counts are votes with each side.</p>
<table><thead><tr><th>Issue</th><th class="n">Side A</th><th class="n">Side B</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<h2>Key votes</h2><p class="cap">Votes decided by one, and votes where {e(p["last"])} stood almost alone. Newest first.</p>
{"".join(vote_html(v, i) for v in key) or '<p class="cap">None.</p>'}
<h2>All contested votes by issue</h2>
{byc}
<h2>About this data</h2>
<p class="cap">Source: Cambridge City Clerk meeting records, through {fd(d["latest"])}. Updated weekly. Issue and side labels are editorial judgments; procedural votes are not assigned a side. <a href="../">Method and full data</a>.</p>
<p class="cap">An independent, nonpartisan project. Not affiliated with the City of Cambridge, any councillor, or any campaign. Spot a mistake? <a href="https://github.com/EliSilvert/cambridge-council-votes/issues/new?title=Correction%3A+{e(name).replace(' ', '+')}&labels=correction">Report it</a>.</p>
</main></body></html>'''
    open(f'{D}/councillors/{slug}.html', 'w').write(page)
open(f'{D}/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'<url><loc>{u}</loc><lastmod>{d["generated"]}</lastmod></url>\n' for u in urls) + '</urlset>\n')
print(len(urls) - 1, 'councillor pages; sitemap', len(urls), 'urls')
