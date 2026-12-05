"""Fetch the City Council meeting list and HTML Final Actions from PrimeGov (2026 onward)."""
import json, os, subprocess, time, datetime
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=os.path.join(BASE,'data','raw')
os.makedirs(f'{R}/pg',exist_ok=True)
def curl(url,path):
    for a in range(3):
        r=subprocess.run(['curl','-sfL','--max-time','120','-A','Mozilla/5.0 (civic data project)','-o',path,url])
        if r.returncode==0 and os.path.exists(path) and os.path.getsize(path)>0: return True
        time.sleep(5)
    return False
d=[]
for y in range(2026,datetime.date.today().year+1):
    p=f'{R}/pg{y}.json'
    if not curl(f'https://cambridgema.primegov.com/api/v2/PublicPortal/ListArchivedMeetings?year={y}',p): raise SystemExit(f'could not fetch meeting list for {y}')
    d+=json.load(open(p))
out=[]
for m in sorted(d,key=lambda m:m['dateTime']):
    if m['committeeId']!=1 or 'CANCEL' in m['title'].upper() or 'DO NOT USE' in m['title']: continue
    fa=[x for x in m['documentList'] if x['templateName']=='HTML Final Actions']
    pdf=[x for x in m['documentList'] if x['templateName'] in ('Final Actions','Minutes')]
    rec=dict(pg_id=m['id'],date=m['dateTime'],title=m['title'],fa_html=fa[0]['id'] if fa else None,
             other_docs=[(x['templateName'],x['id'],x['compileOutputType'],x['templateId']) for x in pdf])
    if fa:
        p=f"{R}/pg/fa{fa[0]['id']}.html"
        if not os.path.exists(p) or os.path.getsize(p)<20000:
            curl(f"https://cambridgema.primegov.com/Portal/Meeting?compiledMeetingDocumentFileId={fa[0]['id']}",p); time.sleep(0.5)
    out.append(rec)
json.dump(out,open(f'{R}/meetings_pg.json','w'),indent=1)
print(len(out),'PrimeGov meetings; latest',out[-1]['date'][:10] if out else None)
