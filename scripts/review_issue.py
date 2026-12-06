"""Write the body of a GitHub issue listing this run's auto-sorted votes (data/new_auto.json).
Prints nothing if there is nothing new. Usage: python scripts/review_issue.py > body.md"""
import json, os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
from categories import CATEGORIES  # noqa: E402
p = os.path.join(BASE, 'data', 'new_auto.json')
new = json.load(open(p)) if os.path.exists(p) else {}
if not new:
    sys.exit(0)
owner = os.environ.get('GITHUB_REPOSITORY_OWNER', '')
site = os.environ.get('SITE_URL', '')
out = [f"{'@' + owner + ' ' if owner else ''}Claude sorted **{len(new)} new split vote{'s' if len(new) != 1 else ''}** this week. "
       "They are live on the site with an \"Auto\" tag. Check each one below.", ""]
for k, a in sorted(new.items(), key=lambda kv: kv[0].split('|')[1]):
    item, date = k.split('|')
    out.append(f"### {item} · {date}")
    out.append(f"> {a['title'][:300]}"); out.append("")
    out.append(f"Result: `{a['result']}` · [clerk record]({a['url']})")
    if a.get('cat'):
        c = CATEGORIES[a['cat']]
        out.append(f"- **Issue:** {c['name']} → topic *{a['topic']}*")
        out.append(f"- **A yes vote supported:** side {a['yes']} ({c[a['yes']]})")
        out.append(f"- **Headline:** {a['head']}")
        out.append(f"- **Confidence:** {a['confidence']}")
    else:
        out.append("- **Left out as procedural / no clear side**")
    out.append(f"- **Why:** {a['reason']}")
    out.append(f"- [ ] Looks right")
    out.append("")
out += ["---",
        "**To fix one:** edit its entry in `data/categories_auto.json` (or move it into `V` in `categories.py` to mark it reviewed; "
        "add a procedural one to `REVIEWED_OTHER`). Commit, and the site rebuilds in about a minute.",
        f"{site}" if site else "",
        "Close this issue when you're done."]
print('\n'.join(out))
