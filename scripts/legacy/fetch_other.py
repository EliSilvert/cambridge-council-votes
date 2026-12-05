import json,re,os,subprocess,time
from concurrent.futures import ThreadPoolExecutor
import os as _os
BASE=_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
R=_os.path.join(BASE,'data','raw')
d=json.load(open(f'{R}/meeting_items.json'))
ids=set()
for mid,res in d.items():
    for lid,label,r in res:
        m=re.search(r'\[(.*?)\]',r)
        if m and m.group(1).lower()!='unanimous' and not label.startswith('POR'): ids.add(lid)
def get(lid):
    p=f'{R}/lf/{lid}.html'
    if os.path.exists(p) and os.path.getsize(p)>5000: return
    for a in range(3):
        subprocess.run(['curl','-sL','--max-time','60','-A','Mozilla/5.0','-o',p,f'https://cambridgema.iqm2.com/Citizens/Detail_LegiFile.aspx?ID={lid}'])
        if os.path.getsize(p)>5000: break
        time.sleep(2)
with ThreadPoolExecutor(4) as ex: list(ex.map(get,sorted(ids)))
json.dump(sorted(ids),open(f'{R}/other_ids.json','w')); print(len(ids))
