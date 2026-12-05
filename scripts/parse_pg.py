import re, html, json, sys
import os as _os
BASE=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
R=_os.path.join(BASE,'data','raw')
KEYS=('RESULT:','YEAS:','NAYS:','PRESENT:','ABSENT:')
IDRE=re.compile(r'^[A-Z]{2,6}\s*\d{4}-\d+\s*$')
def html_lines(p):
    t=open(p,encoding='utf-8',errors='replace').read()
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',t,flags=re.S)
    t=re.sub(r'<div class="item_contents".*?(?=<table|</td>)','',t,flags=re.S)  # attachments
    t=re.sub(r'</p>|<br\s*/?>|</tr>|</h\d>|</div>','\n',t)
    t=re.sub(r'<[^>]+>','',t); t=html.unescape(t).replace('\xa0',' ')
    return [re.sub(r'\s+',' ',l).strip() for l in t.split('\n')]
def pdf_lines(p):
    return [re.sub(r'\s+',' ',l).strip() for l in open(p).read().split('\n')]
def names(v):
    v=v.strip().rstrip(',')
    if v in ('','None'): return []
    return [n.strip() for n in v.split(',') if n.strip()]
ATTACH_MARK=('City Council Report','City Manager Report','Vote Certification Document','Item Title Management','Combine item','View Item Details','Meeting Subscribe')
SPONS=re.compile(r"^(COUNCILLOR|VICE MAYOR|MAYOR) [A-Za-z\-' ]+$")
def parse(lines):
    items=[]; cur=None; key=None; vote=None; buf=[]
    def finalize():
        nonlocal cur
        if cur is None: return
        if cur['item_id'] is None:
            for a in cur['_attach']:
                m=re.search(r'\b(POR|CMA|ORD|RES|APP|COF|COM)[ _](\d{4})[ _-](\d+)',a)
                if m: cur['item_id']=f'{m.group(1)} {m.group(2)}-{m.group(3)}'; cur['id_inferred_from_attachment']=True; break
        if cur['item_id'] is None and re.match(r'(?i)^(an )?ordinance',' '.join(cur['_title'])):
            for a in cur['_attach']:
                m=re.search(r'ORIGINAL (\d{4})[ _-](\d+)',a)
                if m: cur['item_id']=f'ORD {m.group(1)}-{m.group(2)}'; cur['id_inferred_from_attachment']=True; break
        if cur['item_id'] is None: cur['item_id']='UNIDENTIFIED'
        title=' '.join(cur['_title']); notes=list(cur['_notes'])
        m2=re.search(r'\s(CHARTER RIGHT EXERCISED|PLACED ON (THE )?TABLE|TABLED|NO ACTION TAKEN|AMENDED|REFERRED|PASSED TO|FINALIZED)[A-Z0-9 ,.\-]*$',title)
        if m2: notes.append(m2.group(0).strip()); title=title[:m2.start()]
        cur['title']=re.sub(r'^\d+\.\s*','',title).strip(); cur['history_notes']=' | '.join(notes)
        for k in ('_title','_notes','_attach'): del cur[k]
        cur=None
    def new(title_lines):
        nonlocal cur
        cur=dict(item_id=None,title='',history_notes='',sponsors=[],actions=[],_title=list(title_lines),_notes=[],_attach=[],_state='title')
        items.append(cur)
    for l in lines:
        if not l: 
            if key=='ABSENT': key=None
            continue
        num=re.match(r'^(\d+)\.(?: (.*))?$',l)
        roman=re.match(r'^[IVX]+\.(?: |$)',l)
        if roman: finalize(); key=None; buf=[]; continue
        if num: finalize(); key=None; new([num.group(2)] if num.group(2) else []); continue
        if IDRE.match(l):
            iid=re.sub(r'\s+',' ',l.strip())
            if cur is not None and cur['item_id']==iid: cur['_state']='attach'; continue
            if cur is not None and cur['item_id'] is None and not cur['actions']:
                cur['item_id']=iid; cur['_state']='attach'; continue
            finalize(); new([x for x in buf if x]); cur['item_id']=iid; cur['_state']='attach'; buf=[]; key=None
            # buf-derived title may include sponsors
            t=cur['_title']; cur['sponsors']=[x.title() for x in t if SPONS.match(x)]; cur['_title']=[x for x in t if not SPONS.match(x)]
            continue
        if cur is None: buf.append(l); continue
        if l.startswith(KEYS):
            k,v=l.split(':',1); key=k; cur['_state']='votes'
            if k=='RESULT': vote=dict(result=v.strip(),_raw={}); cur['actions'].append(vote)
            elif vote is not None: vote['_raw'][k]=v.strip()
            continue
        if key in ('YEAS','NAYS','PRESENT','ABSENT') and vote is not None:
            prev=vote['_raw'].get(key,'')
            if prev.endswith((',','Mayor','Councillor','Vice')) or re.match(r'^(Councillor|Vice Mayor|Mayor) ',l):
                vote['_raw'][key]=prev+' '+l; continue
        if key=='RESULT' and vote is not None and not vote['result'].endswith(']') and len(l)<120 and not l.startswith(ATTACH_MARK) and cur['_state']=='votes' and not vote['_raw']:
            vote['result']+=' '+l; continue
        key=None
        if cur['_state']=='title':
            if SPONS.match(l): cur['sponsors'].append(l.title()); continue
            if l.startswith(ATTACH_MARK): cur['_state']='attach'; cur['_attach'].append(l); continue
            if re.match(r'^[A-Z0-9 ,.\-]+$',l) and re.search(r'IN COUNCIL|CHARTER RIGHT|TABLE|NO ACTION|AMENDED|REFERRED',l): cur['_notes'].append(l); continue
            if cur['sponsors'] or cur['_title'] and cur['item_id'] is None and len(cur['_title'])>=1 and not cur['_title'][-1].endswith((',',' and','-')) and False:
                cur['_attach'].append(l); continue
            if cur['sponsors']: cur['_attach'].append(l); continue
            cur['_title'].append(l); continue
        cur['_attach'].append(l)
    finalize()
    for it in items:
        it.pop('_state',None)
        for a in it['actions']:
            for k in ('YEAS','NAYS','PRESENT','ABSENT'): a[k]=names(a['_raw'].get(k,''))
            del a['_raw']
    return [it for it in items if it['actions'] or it['item_id']!='UNIDENTIFIED']
if __name__=='__main__':
    ms=json.load(open(f'{R}/meetings_pg.json'))
    out=[]
    for m in ms:
        if m['fa_html']: L=html_lines(f"{R}/pg/fa{m['fa_html']}.html"); src=f"https://cambridgema.primegov.com/Portal/Meeting?compiledMeetingDocumentFileId={m['fa_html']}"
        elif m['date'].startswith('2026-10-19'): L=pdf_lines(f'{R}/pg/fa22590.txt'); src="https://cambridgema.primegov.com/Public/CompiledDocument?compiledMeetingDocumentFileId=22590&compileOutputType=1"
        else: continue
        its=parse(L)
        for it in its: it.update(meeting_date=m['date'][:10],meeting_title=m['title'],source='primegov',source_url=src)
        out+=its
    json.dump(out,open(f'{R}/parsed_pg.json','w'),indent=1)
    por=[i for i in out if i['item_id'].startswith('POR')]
    print(len(out),'items',len(por),'POR', sum(len(i['actions']) for i in por),'POR actions')
