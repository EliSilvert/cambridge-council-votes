import sqlite3, json, re, sys, os, collections, datetime
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,BASE)
from categories import CATEGORIES, V, TOPIC_OF, TOPICS, SUBDIMS
# drafts from scripts/categorize.py; hand-reviewed entries in categories.py always win
AUTO_P=f'{BASE}/data/categories_auto.json'
AUTO={k:a for k,a in (json.load(open(AUTO_P)).items() if os.path.exists(AUTO_P) else []) if a.get('cat') and k not in V}
V=dict(V); TOPIC_OF=dict(TOPIC_OF)
for k,a in AUTO.items(): V[k]=(a['cat'],a['yes'],a['head']); TOPIC_OF[k]=a['topic']
c=sqlite3.connect(f'{BASE}/cambridge_council_votes.sqlite')
LATEST=c.execute('select max(meeting_date) from actions').fetchone()[0]
CUR_FROM=(datetime.date.fromisoformat(LATEST)-datetime.timedelta(days=60)).isoformat()
cl=c.execute('select councillor,first_recorded_vote,last_recorded_vote from councillors').fetchall()
summ={r[0]:r for r in c.execute('select councillor,recorded_votes,imputed_yes,yes,no,present,absent from councillor_summary')}
people=[]
for n,f,l in sorted(cl,key=lambda r:r[0].split()[-1]):
    s=summ.get(n)
    people.append(dict(name=n,slug=re.sub(r'[^a-z0-9]+','-',n.lower()).strip('-'),last=n.split()[-1],first=f,lastVote=l,current=l>=CUR_FROM,
        recorded=s[1],imputed=s[2]))
names=[p['name'] for p in people]
rows=c.execute('''select a.action_id,a.item_id,a.meeting_date,a.result,a.tally,a.source_url,i.title,i.item_type_label,i.sponsors from actions a join items i using(item_id) order by a.meeting_date''').fetchall()
VV=collections.defaultdict(dict)
for aid,n,v in c.execute('select action_id,councillor,vote from votes where recorded=1 or basis="inferred_not_listed"'):
    VV[aid][n]={'yes':'y','no':'n','present':'p','absent':'a','not_listed':'a'}[v]
out=[]; used=set()
for aid,iid,d,res,tal,url,title,typ,spons in rows:
    vs=VV.get(aid,{}); y=[k for k,v in vs.items() if v=='y']; no=[k for k,v in vs.items() if v=='n']; p=[k for k,v in vs.items() if v=='p']
    if not y or not (no or p): continue
    key=f'{iid}|{d}'; cat=V.get(key); used.add(key)
    passed=not re.search(r'FAIL',res,re.I)
    win,lose=(y,no) if passed else (no,y)
    decisive=[] 
    # close vote: winning margin of one (e.g. 5-4, 4-3), or a bare 5-vote majority with at least 3 against or present
    if passed and (len(y)-len(no)==1 or (len(y)==5 and len(no)+len(p)>=3)): decisive=y
    if not passed and 0<=len(no)-len(y)<=1 and len(no)>0: decisive=no
    out.append(dict(id=aid,item=iid,date=d,result=res,title=re.sub(r'\s+',' ',title).strip(),type=typ,sponsors=spons,url=url,
        cat=cat[0] if cat else None,topic=TOPIC_OF.get(key),yes=cat[1] if cat else None,head=cat[2] if cat else None,group=(cat[3] if cat and len(cat)>3 else None),
        passed=passed,v={names.index(k):v for k,v in vs.items() if k in names},decisive=[names.index(k) for k in decisive],
        minority=[names.index(k) for k in lose] if len(lose)<=2 and len(win)>=6 else [],auto=key in AUTO))
missing=set(V)-used-set(AUTO)
print('contested',len(out),'categorized',sum(1 for o in out if o['cat']),'keys not found',missing)
topics={t:V[ks[0]][0] for t,ks in TOPICS.items()}
for a in AUTO.values(): topics.setdefault(a['topic'],a['cat'])
json.dump(dict(generated=datetime.date.today().isoformat(),latest=LATEST,people=people,cats=CATEGORIES,subs=SUBDIMS,topics=topics,votes=out),open(f'{BASE}/dashboard/data.json','w'),separators=(',',':'),ensure_ascii=False)
print(os.path.getsize(f'{BASE}/dashboard/data.json'))

# sponsored policy orders, for "who to contact"
sp=collections.defaultdict(list)
for iid,n,o in c.execute('select item_id,councillor,sponsor_order from sponsors order by item_id,sponsor_order'):
    if n in names: sp[iid].append(names.index(n))
orders=[]
for iid,t,d,res in c.execute("select item_id,title,first_action_date,final_result_category from items where item_type='POR'"):
    if iid in sp: orders.append([iid,d,re.sub(r'\s+',' ',t).strip()[:220],sp[iid],res])
orders.sort(key=lambda o:o[1],reverse=True)
json.dump(orders,open(f'{BASE}/dashboard/orders.json','w'),separators=(',',':'),ensure_ascii=False)
print('orders',len(orders),os.path.getsize(f'{BASE}/dashboard/orders.json'))
