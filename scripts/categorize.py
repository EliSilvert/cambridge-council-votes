"""Draft an issue, topic and side for each new split vote that has no category yet.

Hand-reviewed categories live in categories.py (V). This script only fills in votes that are
in neither V nor data/categories_auto.json, using Claude, and writes its drafts to
data/categories_auto.json. The site labels these drafts "auto" until someone reviews them
(to accept one, move it into categories.py V and delete it from the JSON file).

Needs ANTHROPIC_API_KEY. With --dry-run it lists the votes it would send and makes no calls.
"""
import json, os, re, sqlite3, sys
from typing import Literal, Optional

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
from categories import CATEGORIES, V, TOPICS, REVIEWED_OTHER  # noqa: E402

AUTO = os.path.join(BASE, 'data', 'categories_auto.json')
MAX_PER_RUN = 40  # bounds the cost of a single run (~a few cents per vote)


def split_votes():
    """Every action with at least one yes and at least one no or present."""
    c = sqlite3.connect(os.path.join(BASE, 'cambridge_council_votes.sqlite'))
    rows = c.execute('''select a.action_id, a.item_id, a.meeting_date, a.meeting_type, a.result, i.title, i.item_type_label, i.sponsors, a.source_url
                        from actions a join items i using(item_id) order by a.meeting_date, a.action_id''').fetchall()
    votes = {}
    for aid, n, v in c.execute("select action_id, councillor, vote from votes where recorded=1"):
        votes.setdefault(aid, {})[n] = v
    hist = {}
    for iid, d, res in c.execute('select item_id, meeting_date, result from actions order by meeting_date, action_id'):
        hist.setdefault(iid, []).append(f'{d}: {res}')
    out = []
    for aid, iid, d, mtype, res, title, typ, spons, url in rows:
        vs = votes.get(aid, {})
        if not any(v == 'yes' for v in vs.values()) or not any(v in ('no', 'present') for v in vs.values()):
            continue
        out.append(dict(key=f'{iid}|{d}', item=iid, date=d, url=url, meeting=mtype, result=res, type=typ, sponsors=spons,
                        title=re.sub(r'\s+', ' ', title).strip(), votes=vs, history=hist.get(iid, [])))
    return out


def load_auto():
    return json.load(open(AUTO)) if os.path.exists(AUTO) else {}


def build_system():
    cats = '\n'.join(f'- {k}: {c["name"]}\n    side A = {c["A"]}\n    side B = {c["B"]}' for k, c in CATEGORIES.items())
    topics = {}
    for t, ks in TOPICS.items():
        topics.setdefault(V[ks[0]][0], []).append(t)
    tlist = '\n'.join(f'- {k}: ' + '; '.join(ts) for k, ts in topics.items())
    examples = []
    for t, ks in TOPICS.items():
        k = ks[0]; cat, side, head = V[k][:3]
        examples.append(f'- {k} -> category={cat}, yes_supports={side}, topic="{t}", headline="{head}"')
    ex = '\n'.join(examples[:30])
    return f"""You help maintain a neutral, educational record of how Cambridge, Massachusetts City Council members vote.
For one split vote (at least one councillor voted no or present), you decide which public-policy debate it belongs to,
and which side of that debate a YES vote supported. Voters use this to compare councillors, so accuracy and neutrality
matter more than coverage.

The issue categories, each with two sides:
{cats}

Existing topics within each category (reuse one when it fits; otherwise propose a short new topic name, 2-5 words):
{tlist}

Examples of hand-reviewed decisions (item | meeting date):
{ex}

Rules:
- Use category "other" when the vote is procedural (tabling, referral, charter right, scheduling, minutes,
  reconsideration with no clear policy direction), about a single person or ceremony, or when you cannot tell which
  side a yes vote supported. A wrong side is worse than "other".
- yes_supports is "A" or "B" for the category's sides, and null when category is "other".
- A motion to table, delay, refer or file usually supports the side that wants to slow or stop the underlying item,
  but only assign a side if the underlying item clearly belongs to a debate above.
- headline: a plain, neutral description of what a YES vote did, under 80 characters, starting with a verb
  (e.g. "Delay the Broadway bike lane"). No loaded words, no praise or criticism, no councillor names.
- confidence: "high" only when the title alone makes the category and side unambiguous.
- reason: one short sentence explaining the choice."""


def main():
    dry = '--dry-run' in sys.argv
    auto = load_auto()
    todo = [s for s in split_votes() if s["key"] not in V and s["key"] not in REVIEWED_OTHER and s["key"] not in auto]
    print(f'{len(todo)} split votes need a category')
    if not todo:
        if os.environ.get('ANTHROPIC_API_KEY') and not dry:
            import anthropic  # free call (no tokens) so a bad or expired key fails the run and GitHub emails the owner
            m = anthropic.Anthropic().models.retrieve('claude-opus-5-5')
            print('API key OK:', m.id)
        return
    todo = todo[-MAX_PER_RUN:]  # newest first if there is a backlog
    if not dry and not os.environ.get('ANTHROPIC_API_KEY'):
        print('ANTHROPIC_API_KEY is not set; skipping. These votes will show as uncategorized until the next run.')
        return
    if dry:
        for s in todo:
            print(' ', s['key'], s['title'][:90])
        return

    import anthropic
    from pydantic import BaseModel

    class Decision(BaseModel):
        category: Literal['housing', 'streets', 'curb', 'policing', 'climate', 'labor', 'world', 'governance', 'spending', 'other']
        yes_supports: Optional[Literal['A', 'B']]
        topic: Optional[str]
        headline: str
        confidence: Literal['high', 'medium', 'low']
        reason: str

    assert set(Decision.model_fields['category'].annotation.__args__) - {'other'} == set(CATEGORIES), 'category list out of date'
    client = anthropic.Anthropic()
    new_keys = []
    system = build_system()
    for s in todo:
        tally = {k: [n for n, v in s['votes'].items() if v == k] for k in ('yes', 'no', 'present', 'absent')}
        msg = (f"Item: {s['item']} ({s['type']})\nMeeting: {s['date']} {s['meeting']}\nSponsors: {s['sponsors'] or 'none listed'}\n"
               f"Title: {s['title']}\nThis vote's result: {s['result']}\n"
               f"Yes: {', '.join(tally['yes'])}\nNo: {', '.join(tally['no']) or '-'}\nPresent: {', '.join(tally['present']) or '-'}\n"
               f"All actions on this item: " + ' | '.join(s['history']))
        try:
            r = client.beta.messages.parse(
                model='claude-opus-5-5',
                max_tokens=4000,
                betas=['server-side-fallback-2026-07-01'],
                fallbacks='default',
                output_config={'effort': 'high'},
                system=[{'type': 'text', 'text': system, 'cache_control': {'type': 'ephemeral'}}],
                messages=[{'role': 'user', 'content': msg}],
                output_format=Decision,
            )
        except anthropic.APIStatusError as e:
            print('  API error on', s['key'], e.status_code, e.message); break
        except anthropic.APIConnectionError as e:
            print('  connection error on', s['key'], e); break
        if r.stop_reason == 'refusal' or r.parsed_output is None:
            print('  no decision for', s['key'], r.stop_reason); continue
        d = r.parsed_output
        if d.category == 'other' or d.yes_supports is None:
            auto[s['key']] = dict(cat=None, reason=d.reason, model=r.model)
        else:
            auto[s['key']] = dict(cat=d.category, yes=d.yes_supports, topic=(d.topic or CATEGORIES[d.category]['name']).strip(),
                                  head=d.headline.strip(), confidence=d.confidence, reason=d.reason, model=r.model)
        print(' ', s['key'], '->', auto[s['key']].get('cat'), auto[s['key']].get('yes', ''), auto[s['key']].get('head', d.reason)[:80])
        json.dump(auto, open(AUTO, 'w'), indent=1, ensure_ascii=False, sort_keys=True)
        new_keys.append(s['key'])
        # list of this run's drafts, for the review email (scripts/review_issue.py)
        json.dump({k: dict(auto[k], title=t['title'], url=t['url'], result=t['result']) for k in new_keys for t in todo if t['key'] == k},
                  open(os.path.join(BASE, 'data', 'new_auto.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
