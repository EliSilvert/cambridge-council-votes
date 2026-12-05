import json, re, sqlite3, csv, os, datetime, collections
import os as _os
BASE=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
R=_os.path.join(BASE,'data','raw')
OUT=BASE
os.makedirs(OUT,exist_ok=True)
CANON={'azeem':'Burhan Azeem','carlone':'Dennis J. Carlone','mallon':'Alanna Mallon','mcgovern':'Marc C. McGovern','nolan':'Patricia Nolan',
 'siddiqui':'Sumbul Siddiqui','simmons':'E. Denise Simmons','toner':'Paul F. Toner','zondervan':'Quinton Zondervan','pickett':'Joan F. Pickett',
 'sobrinho-wheeler':'Jivan Sobrinho-Wheeler','wilson':'Ayesha M. Wilson','al-zubi':'Ayah Al-Zubi','flaherty':'Timothy J. Flaherty','zusy':'Catherine Zusy','toomey':'Timothy J. Toomey','sibrinho-wheeler':'Jivan Sobrinho-Wheeler','wheeler':'Jivan Sobrinho-Wheeler','al-azubi':'Ayah Al-Zubi','al-zub':'Ayah Al-Zubi','siddiquii':'Sumbul Siddiqui'}
unmatched=collections.Counter()
def canon(n):
    s=re.sub(r'^(Councill?or|Concillor|Councilor|Vice Mayor|Mayor|City Clerk)\s+','',n.strip(),flags=re.I).strip()
    key=s.split()[-1].lower() if s else ''
    if key in CANON: return CANON[key]
    unmatched[n]+=1; return n.strip()
def norm_id(s):
    m=re.match(r'([A-Z]+)\s*(?:(\d{4})\s*#\s*|-?(\d{2,4})-)0*(\d+)',s.strip())
    t=m.group(1); y=int(m.group(2) or m.group(3)); y=y+2000 if y<100 else y
    return f'{t} {y}-{int(m.group(4))}', y, int(m.group(4))
ITEM_TYPES={'POR':'Policy order','CMA':'City Manager agenda item','APP':'Application/petition','COM':'Communication','RES':'Resolution','COF':'Committee report',
 'ORD':'Ordinance','CC':'Committee report','AR':'Awaiting report','PET':'Petition','REC':'Reconsideration','RECON':'Reconsideration','AWRPT':'Awaiting report'}
def category(r):
    u=r.upper()
    for k,c in [('FAIL','failed'),('WITHDRAWN','withdrawn'),('RECONSIDER','reconsideration'),('CHARTER RIGHT','charter_right'),('NO ACTION','no_action_taken'),
                ('TABLE','tabled'),('ADOPTED AS AMENDED','adopted_as_amended'),('ADOPTED','adopted'),('ORDAINED','ordained'),('SECOND READING','passed_to_second_reading'),
                ('REFER','referred'),('PLACED ON FILE','placed_on_file'),('FILED','placed_on_file'),('POSTPONED','postponed'),('CONTINUED','continued')]:
        if k in u: return c
    return 'other'
def tally(r):
    m=re.search(r'\[([^\]]+)\]\s*$',r) or re.search(r'\b(VV\s*\d+)\s*$',r); return m.group(1) if m else ''
def method(t,has):
    if t.upper().startswith('VV'): return 'voice_vote'
    if t.upper()=='UNANIMOUS': return 'unanimous_names_listed' if has else 'unanimous_no_names'
    if re.match(r'^\d+(\s*TO\s*\d+|(-\d+)+)$',t.upper()): return 'roll_call' if has else 'tally_only_no_names'
    return 'roll_call' if has else 'no_vote_recorded'
actions=[]
# --- iqm2: meetings before 2026, plus Jan 12 2026 (PrimeGov has no HTML final actions for it)
for a in json.load(open(f'{R}/parsed_iqm2.json')):
    dt=datetime.datetime.strptime(a['meeting_datetime'],'%b %d, %Y %I:%M %p')
    if dt<datetime.datetime(2022,1,1): continue
    if dt>=datetime.datetime(2026,1,1) and dt.date()!=datetime.date(2026,1,12): continue
    iid,y,n=norm_id(a['item_id'])
    actions.append(dict(item_id=iid,year=y,number=n,title=a['title'],sponsors=[canon(s) for s in a['sponsors']],history_notes=a['history_notes'],
        meeting_date=dt.date().isoformat(),meeting_time=dt.strftime('%H:%M'),meeting_body=a['meeting_group'],meeting_type=a['meeting_type'],
        result=a['result'],next_meeting=a['next'],clerk_comment=a['comment'],YEAS=a['YEAS'],NAYS=a['NAYS'],PRESENT=a['PRESENT'],ABSENT=a['ABSENT'],
        source='iqm2 (legacy Open Meeting Portal)',source_url=a['source_url'],meeting_url=f"https://cambridgema.iqm2.com/Citizens/Detail_Meeting.aspx?ID={a['meeting_id']}"))
# --- PrimeGov: 2026 meetings
pg=[i for i in json.load(open(f'{R}/parsed_pg.json')) if not i['item_id'].startswith(('AR','AWRPT'))]
pg=[i for i in pg if not (i['item_id']=='UNIDENTIFIED' and re.match(r'(?i)^minutes',i['title']))]
_unk={}
for i in pg:
    if i['item_id']=='UNIDENTIFIED':
        k=(i['title'][:120]); _unk.setdefault(k,f'UNK {i["meeting_date"][:4]}-{len(_unk)+1}'); i['item_id']=_unk[k]
ITEM_TYPES_EXTRA={'UNK':'Unnumbered item (no ID in source)'}
best={}
for i in pg:
    k=norm_id(i['item_id'])[0]; b=best.setdefault(k,dict(title='',sponsors=[]))
    t=i['title']
    if 'Combine item' not in t and 'Subscribe' not in t and 'Vote Certification' not in t and len(t)>len(b['title']): b['title']=t
    if len(i['sponsors'])>len(b['sponsors']): b['sponsors']=i['sponsors']
prior={(i['item_id'],i['meeting_date'],tuple(a['result'] for a in i['actions'])) for i in pg}
for i in pg:
    if i['meeting_date']=='2026-01-12': continue
    if i['meeting_title'].startswith('Continued'):
        prev=(datetime.date.fromisoformat(i['meeting_date'])-datetime.timedelta(days=1)).isoformat()
        if (i['item_id'],prev,tuple(a['result'] for a in i['actions'])) in prior: continue
    if i['meeting_date']=='2026-10-19': i['meeting_title']+=' (continued Oct 20, 2026; one combined Final Actions published for both nights)'
    iid,y,n=norm_id(i['item_id'])
    for a in i['actions']:
        actions.append(dict(item_id=iid,year=y,number=n,title=best[iid]['title'],sponsors=[canon(s) for s in best[iid]['sponsors']],history_notes=i['history_notes'],
            meeting_date=i['meeting_date'],meeting_time='',meeting_body='City Council',meeting_type=i['meeting_title'],result=a['result'],next_meeting='',clerk_comment='',
            YEAS=a['YEAS'],NAYS=a['NAYS'],PRESENT=a['PRESENT'],ABSENT=a['ABSENT'],source='PrimeGov (current portal, HTML/PDF Final Actions)',source_url=i['source_url'],meeting_url=i['source_url']))
# dedupe identical actions
seen=set(); A=[]
for a in sorted(actions,key=lambda a:(a['meeting_date'],a['meeting_time'],a['year'],a['number'])):
    k=(a['item_id'],a['meeting_date'],a['meeting_type'],a['result'],tuple(a['YEAS']),tuple(a['NAYS']))
    if k in seen: continue
    seen.add(k); A.append(a)
for n,a in enumerate(A,1):
    a['action_id']=n; a['result_category']=category(a['result']); a['tally']=tally(a['result'])
    a['votes']=[(canon(x),v) for v,key in [('yes','YEAS'),('no','NAYS'),('present','PRESENT'),('absent','ABSENT')] for x in a[key]]
    a['has_roll_call']=int(bool(a['votes']))
    a['split_vote']=int(any(v in('no','present') for _,v in a['votes']))
    a['vote_method']=method(a['tally'],a['has_roll_call'])
# seated members inferred from first/last recorded appearance
span={}
for a in A:
    for n,v in a['votes']:
        f,l=span.get(n,(a['meeting_date'],a['meeting_date'])); span[n]=(min(f,a['meeting_date']),max(l,a['meeting_date']))
for a in A:
    if a['vote_method'] in ('roll_call','unanimous_names_listed'):
        listed={n for n,_ in a['votes']}
        a['not_listed']=[n for n,(f,l) in span.items() if f<=a['meeting_date']<=l and n not in listed]
    else: a['not_listed']=[]
    a['imputed']=[]
    seated=[n for n,(f,l) in span.items() if f<=a['meeting_date']<=l]
    named={n for n,_ in a['votes']}
    if a['vote_method']=='voice_vote':
        a['imputed']=[(n,'yes','imputed_voice_vote') for n in seated if n not in named]
    elif a['vote_method']=='tally_only_no_names' and re.match(r'^\d+-0(-0)*$',a['tally']):
        a['imputed']=[(n,'yes','imputed_unanimous_tally') for n in seated]
    elif a['vote_method']=='no_vote_recorded' and a['result_category'] in ('adopted','adopted_as_amended','ordained','placed_on_file','referred'):
        a['imputed']=[(n,'yes','imputed_untallied_adoption') for n in seated]
# policy orders
po={}
for a in A:
    p=po.setdefault(a['item_id'],dict(item_id=a['item_id'],year=a['year'],number=a['number'],title=a['title'],sponsors=a['sponsors'],first_action_date=a['meeting_date'],
        last_action_date=a['meeting_date'],final_result=a['result'],final_result_category=a['result_category'],n_actions=0,n_roll_calls=0,ever_split=0))
    if len(a['title'])>len(p['title']): p['title']=a['title']
    if len(a['sponsors'])>len(p['sponsors']): p['sponsors']=a['sponsors']
    p['last_action_date']=a['meeting_date']; p['final_result']=a['result']; p['final_result_category']=a['result_category']
    p['n_actions']+=1; p['n_roll_calls']+=a['has_roll_call']; p['ever_split']|=a['split_vote']
# write sqlite
db=f'{OUT}/cambridge_council_votes.sqlite'
if os.path.exists(db): os.remove(db)
c=sqlite3.connect(db)
c.executescript('''
CREATE TABLE items(item_id TEXT PRIMARY KEY, item_type TEXT, item_type_label TEXT, year INT, number INT, title TEXT, sponsors TEXT, first_action_date TEXT, last_action_date TEXT,
  final_result TEXT, final_result_category TEXT, n_actions INT, n_roll_calls INT, ever_split INT);
CREATE TABLE actions(action_id INT PRIMARY KEY, item_id TEXT REFERENCES items(item_id), meeting_date TEXT, meeting_time TEXT, meeting_body TEXT, meeting_type TEXT,
  result TEXT, result_category TEXT, tally TEXT, vote_method TEXT, has_roll_call INT, n_not_listed INT, split_vote INT, next_meeting TEXT, clerk_comment TEXT, history_notes TEXT, source TEXT, source_url TEXT, meeting_url TEXT);
CREATE TABLE votes(action_id INT REFERENCES actions(action_id), item_id TEXT, meeting_date TEXT, councillor TEXT, vote TEXT CHECK(vote IN ('yes','no','present','absent','not_listed')), recorded INT, basis TEXT);
CREATE TABLE councillors(councillor TEXT PRIMARY KEY, first_recorded_vote TEXT, last_recorded_vote TEXT);
CREATE TABLE sponsors(item_id TEXT, councillor TEXT, sponsor_order INT);
CREATE INDEX v1 ON votes(councillor); CREATE INDEX v2 ON votes(item_id); CREATE INDEX a1 ON actions(item_id);
''')
c.executemany('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',[(p['item_id'],p['item_id'].split()[0],{**ITEM_TYPES,**ITEM_TYPES_EXTRA}.get(p['item_id'].split()[0],p['item_id'].split()[0]),p['year'],p['number'],p['title'],'; '.join(p['sponsors']),p['first_action_date'],p['last_action_date'],
    p['final_result'],p['final_result_category'],p['n_actions'],p['n_roll_calls'],p['ever_split']) for p in po.values()])
c.executemany('INSERT INTO actions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',[(a['action_id'],a['item_id'],a['meeting_date'],a['meeting_time'],a['meeting_body'],a['meeting_type'],a['result'],
    a['result_category'],a['tally'],a['vote_method'],a['has_roll_call'],len(a['not_listed']),a['split_vote'],a['next_meeting'],a['clerk_comment'],a['history_notes'],a['source'],a['source_url'],a['meeting_url']) for a in A])
def basis(a):
    return 'recorded_unanimous_list' if a['vote_method']=='unanimous_names_listed' else 'recorded'
c.executemany('INSERT INTO votes VALUES(?,?,?,?,?,?,?)',[(a['action_id'],a['item_id'],a['meeting_date'],n,v,1,basis(a)) for a in A for n,v in a['votes']]
  +[(a['action_id'],a['item_id'],a['meeting_date'],n,'not_listed',0,'inferred_not_listed') for a in A for n in a['not_listed']]
  +[(a['action_id'],a['item_id'],a['meeting_date'],n,v,0,b) for a in A for n,v,b in a['imputed']])
c.executemany('INSERT INTO councillors VALUES(?,?,?)',sorted((n,f,l) for n,(f,l) in span.items()))
c.executemany('INSERT INTO sponsors VALUES(?,?,?)',[(p['item_id'],s,k) for p in po.values() for k,s in enumerate(p['sponsors'],1)])
c.executescript('''
CREATE VIEW vote_matrix AS SELECT a.action_id, a.item_id, a.meeting_date, p.title, a.result,
''' + ','.join(f"MAX(CASE WHEN v.councillor='{n}' THEN v.vote END) AS \"{n}\"" for n in sorted(set(CANON.values())-{'Timothy J. Toomey'})) + '''
 FROM actions a JOIN items p USING(item_id) LEFT JOIN votes v USING(action_id) WHERE a.has_roll_call=1 AND v.recorded=1 GROUP BY a.action_id;
CREATE VIEW policy_orders AS SELECT * FROM items WHERE item_type='POR';
CREATE VIEW councillor_summary AS SELECT councillor, SUM(recorded) AS recorded_votes, SUM(basis LIKE 'imputed%') AS imputed_yes, SUM(vote='yes') AS yes, SUM(vote='no') AS no, SUM(vote='present') AS present, SUM(vote='absent') AS absent, SUM(vote='not_listed') AS not_listed_inferred,
 MIN(meeting_date) AS first_vote, MAX(meeting_date) AS last_vote FROM votes GROUP BY councillor;
''')
c.commit()
for t in ['items','actions','votes','sponsors','councillors','vote_matrix','councillor_summary']:
    cur=c.execute(f'SELECT * FROM {t}'); cols=[d[0] for d in cur.description]
    with open(f'{OUT}/{t}.csv','w',newline='') as f:
        w=csv.writer(f); w.writerow(cols); w.writerows(cur)
print(collections.Counter(a['vote_method'] for a in A)); print('policy orders',len(po),'actions',len(A),'votes',sum(len(a['votes']) for a in A))
print('unmatched names',unmatched.most_common(20))
