import re, html, json, subprocess, sys
import os as _os
BASE=_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
R=_os.path.join(BASE,'data','raw')
out=[]
for y in range(2022,2027):
    f=f'{R}/cal{y}.html'
    0 and subprocess.run(['curl','-sL','-A','Mozilla/5.0','-o',f,f'https://cambridgema.iqm2.com/Citizens/Calendar.aspx?From=1/1/{y}&To=12/31/{y}'],check=True)
    t=open(f).read()
    for r in re.split(r'<div class="Row MeetingRow',t)[1:]:
        ids=re.findall(r'Detail_Meeting\.aspx\?ID=(\d+)',r)
        txt=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' | ',r)))
        parts=[p.strip() for p in txt.split('|') if p.strip()]
        if not ids: continue
        tl=[p for p in parts if re.match(r'^[A-Z].* - .+',p) and not re.match(r'^[A-Z][a-z]+, \d{4}$',p)]; title=tl[-1] if tl else parts[-1]; dm=re.search(r'[A-Z][a-z]{2} \d{1,2}, \d{4} \d{1,2}:\d{2} [AP]M',txt); date=dm.group(0) if dm else ''
        if not title.startswith('City Council'): continue
        out.append(dict(id=int(ids[0]),date=date,title=title,cancelled='Cancelled' in parts,has_minutes='Minutes' in parts))
json.dump(out,open(f'{R}/meetings_iqm2.json','w'),indent=1)
from collections import Counter
print(len(out)); print(Counter(m['title'] for m in out)); print(out[-3:])
