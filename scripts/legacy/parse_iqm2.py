import re, html, json, os, glob
import os as _os
BASE=_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
R=_os.path.join(BASE,'data','raw')
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
out=[]
for f in sorted(glob.glob(f'{R}/lf/*.html')):
    lid=int(os.path.basename(f)[:-5]); t=open(f,encoding='utf-8',errors='replace').read()
    ttl=clean(re.search(r'<title>(.*?)</title>',t,re.S).group(1))
    m=re.match(r'([A-Z]+ \d{4} # ?\d+|[A-Z]+-\d{2,4}-\d+)\s*(.*?)\s*- Cambridge City, MA$',ttl)
    if not m: print('skip',lid,ttl[:80]); continue
    item_id=m.group(1)
    head=re.search(r'LegiFileHeading">(.*?)</h1>',t,re.S); heading=clean(head.group(1)) if head else m.group(2)
    notes=''
    m2=re.search(r'\s((CHARTER RIGHT|PLACED ON (THE )?TABLE|TABLED|NO ACTION TAKEN|AMENDED|REFERRED|ORDER ADOPTED|ADOPTED|RECONSIDERATION|FILED)[A-Z0-9 ,.\-#:]*)$',heading)
    title=heading
    if m2: notes=m2.group(1); title=heading[:m2.start()]
    sp=re.search(r'<strong>Sponsors</strong>:</th><td>(.*?)</td>',t,re.S); sponsors=clean(sp.group(1)) if sp else ''
    cat=re.search(r'<strong>Category</strong>:</th><td>(.*?)</td>',t,re.S)
    hist=t[t.find('MeetingHistory'):]
    for sec in re.split(r'<tr class="HeaderRow HistorySection">',hist)[1:]:
        mm=re.search(r'Detail_Meeting\.aspx\?ID=(\d+)"[^>]*>(.*?)</a>',sec)
        grp=clean(re.search(r'lblMeetingGroup_\d+"[^>]*>(.*?)</span>',sec,re.S).group(1))
        typ=clean(re.search(r'lblMeetingType_\d+"[^>]*>(.*?)</span>',sec,re.S).group(1))
        com=re.search(r'class="Comments">(.*?)</div>',sec,re.S)
        for vr in re.findall(r"<table[^>]*class='VoteRecord'>(.*?)</table>",sec,re.S):
            a=dict(result='',next='',YEAS=[],NAYS=[],PRESENT=[],ABSENT=[],OTHER=[])
            for role,val in re.findall(r"<td class='Role'>(.*?)</td>(.*?)</tr>",vr,re.S):
                role=clean(role).rstrip(':'); 
                if role=='RESULT':
                    a['result']=clean(re.search(r"class='Result'>(.*?)</td>",val,re.S).group(1))
                    nx=re.search(r"class='Next'>(.*?)</td>",val,re.S); a['next']=clean(nx.group(1)) if nx else ''
                else:
                    names=[n.strip() for n in clean(val).split(',') if n.strip()]
                    if role in a: a[role]=names
                    else: a['OTHER']+= [f'{role}: {n}' for n in names]
            out.append(dict(item_id=item_id,legifile_id=lid,title=title,history_notes=notes,sponsors=[s.strip() for s in re.split(r',(?![^()]*\))',sponsors) if s.strip()] if sponsors else [],
                category=clean(cat.group(1)) if cat else '',meeting_id=int(mm.group(1)),meeting_datetime=clean(mm.group(2)),meeting_group=grp,meeting_type=typ,
                comment=clean(com.group(1)) if com else '',source='iqm2',source_url=f'https://cambridgema.iqm2.com/Citizens/Detail_LegiFile.aspx?ID={lid}',**a))
json.dump(out,open(f'{R}/parsed_iqm2.json','w'),indent=1)
print(len(out),'actions from',len({o['legifile_id'] for o in out}),'files')
