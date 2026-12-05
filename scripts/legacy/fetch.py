import re, html, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import os as _os
BASE=_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
R=_os.path.join(BASE,'data','raw')
os.makedirs(f'{R}/meet',exist_ok=True); os.makedirs(f'{R}/lf',exist_ok=True)
B='https://cambridgema.iqm2.com/Citizens/'
def get(url,path):
    if os.path.exists(path) and os.path.getsize(path)>5000: return open(path,encoding='utf-8',errors='replace').read()
    import subprocess
    for a in range(4):
        r=subprocess.run(['curl','-sL','--max-time','60','-A','Mozilla/5.0','-o',path,url])
        if r.returncode==0 and os.path.exists(path) and os.path.getsize(path)>5000:
            time.sleep(0.2); return open(path,encoding='utf-8',errors='replace').read()
        time.sleep(2*(a+1)); err=r.returncode
    print('FAIL',url,err,file=sys.stderr); return ''
meetings=[m for m in json.load(open(f'{R}/meetings_iqm2.json')) if not m['cancelled'] and 'TEST' not in m['title']]
items={}  # legifile id -> list of (meeting id, label, item result)
def do_meeting(m):
    t=get(f"{B}Detail_Meeting.aspx?ID={m['id']}",f"{R}/meet/{m['id']}.html")
    res=[]
    for lid,label,rest in re.findall(r"Detail_LegiFile\.aspx\?Frame=&MeetingID=\d+&MediaPosition=&ID=(\d+)&CssClass='>(.*?)</a>(.*?)</td>",t,flags=re.S):
        label=html.unescape(re.sub(r'<[^>]+>','',label)).strip()
        r=re.search(r"ItemVoteResult'>(.*?)</span>",rest,flags=re.S)
        res.append((int(lid),label,html.unescape(r.group(1)).strip() if r else ''))
    return m['id'],res
with ThreadPoolExecutor(4) as ex:
    allres=dict(ex.map(do_meeting,meetings))
json.dump(allres,open(f'{R}/meeting_items.json','w'))
por={lid for res in allres.values() for lid,label,_ in res if label.startswith('POR')}
print('meetings',len(allres),'items',sum(len(v) for v in allres.values()),'POR files',len(por),flush=True)
def do_lf(lid):
    get(f"{B}Detail_LegiFile.aspx?ID={lid}",f"{R}/lf/{lid}.html")
with ThreadPoolExecutor(4) as ex:
    for i,_ in enumerate(ex.map(do_lf,sorted(por))):
        if i%500==0: print(i,flush=True)
print('done')
