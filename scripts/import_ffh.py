import requests, re, json, time
from bs4 import BeautifulSoup
from urllib.parse import urljoin,urlsplit
from collections import deque
ROOT='https://www.ffhandball.fr/competitions/saison-2026-2027-22/'
session=requests.Session()
session.headers['User-Agent']='HandballCareerDataImport/1.0'
queue=deque([ROOT]); seen=set(); records=[]; errors=[]
while queue and len(seen)<15000:
    url=queue.popleft()
    if url in seen: continue
    seen.add(url)
    try:
        r=session.get(url,timeout=30); r.raise_for_status()
        soup=BeautifulSoup(r.text,'html.parser')
        for a in soup.select('a[href]'):
            link=urljoin(url,a['href']).split('#')[0]
            if link.startswith(ROOT) and link not in seen and link not in queue: queue.append(link)
        title=' '.join(x.get_text(' ',strip=True) for x in soup.select('h1,h2'))
        for table in soup.select('table'):
            rows=table.select('tr')
            if not rows: continue
            headers=[x.get_text(' ',strip=True).lower() for x in rows[0].select('th,td')]
            idx=next((i for i,h in enumerate(headers) if h in ('équipe','equipes','équipes','club','clubs','equipe')),None)
            if idx is None: continue
            teams=[]
            for row in rows[1:]:
                cells=row.select('td')
                if len(cells)<=idx: continue
                name=cells[idx].get_text(' ',strip=True)
                if name:
                    match=re.search(r'\s+-\s*(\d+)$',name)
                    teams.append({'name':name,'club':name[:match.start()].strip() if match else name,'rank':int(match.group(1))+1 if match else 1})
            if teams: records.append({'source':url,'title':title,'teams':teams})
    except Exception as e: errors.append({'url':url,'error':str(e)})
    time.sleep(.25)
report={'pages':len(seen),'remaining':len(queue),'tables':len(records),'errors':errors}
with open('ffh-import-report.json','w') as f: json.dump(report,f,ensure_ascii=False,indent=2)
with open('ffh-candidate-data.json','w') as f: json.dump(records,f,ensure_ascii=False,indent=2)
print(report)
if not records: raise SystemExit('No tables found: inspect dynamic catalogue before integrating')
