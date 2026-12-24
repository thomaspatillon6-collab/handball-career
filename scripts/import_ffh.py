from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from collections import deque
from urllib.parse import urljoin,urlsplit
import json,re,time
ROOT='https://www.ffhandball.fr/competitions/saison-2026-2027-22/'
queue=deque(ROOT+x+'/' for x in ('national','regional','departemental'))
seen=set(); records=[]; errors=[]; samples=[]
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(locale='fr-FR')
    while queue and len(seen)<10000:
        url=queue.popleft()
        if url in seen: continue
        seen.add(url)
        try:
            page.goto(url,wait_until='domcontentloaded',timeout=45000)
            page.wait_for_timeout(1200)
            soup=BeautifulSoup(page.content(),'html.parser')
            title=' '.join(x.get_text(' ',strip=True) for x in soup.select('h1,h2,h3'))
            for a in soup.select('a[href]'):
                link=urljoin(url,a['href']).split('#')[0]
                if link.startswith(ROOT) and any(link.startswith(ROOT+x+'/') for x in ('national','regional','departemental')) and link not in seen and link not in queue: queue.append(link)
            for table in soup.select('table'):
                rows=table.select('tr')
                if not rows: continue
                headers=[x.get_text(' ',strip=True).lower() for x in rows[0].select('th,td')]
                idx=next((i for i,h in enumerate(headers) if re.search(r'équipe|equipe|club',h)),None)
                if idx is None: continue
                teams=[]
                for row in rows[1:]:
                    cells=row.select('td')
                    if len(cells)<=idx: continue
                    name=cells[idx].get_text(' ',strip=True)
                    if name:
                        m=re.search(r'\s+-\s*(\d+)$',name)
                        teams.append({'name':name,'club':name[:m.start()].strip() if m else name,'rank':int(m.group(1))+1 if m else 1})
                if teams: records.append({'source':url,'title':title,'teams':teams})
            if len(samples)<20: samples.append({'url':url,'title':title,'text':soup.get_text(' ',strip=True)[:5000],'tables':len(soup.select('table'))})
            print('PAGE',len(seen),'QUEUE',len(queue),'TABLES',len(records),url,flush=True)
        except Exception as e: errors.append({'url':url,'error':str(e)})
    browser.close()
report={'pages':len(seen),'remaining':len(queue),'tables':len(records),'team_rows':sum(len(r['teams']) for r in records),'errors':errors,'samples':samples}
for name,data in [('ffh-import-report.json',report),('ffh-candidate-data.json',records)]:
    with open(name,'w') as f: json.dump(data,f,ensure_ascii=False,indent=2)
print(json.dumps(report,ensure_ascii=False)[:30000])
if not records: raise SystemExit('No tables extracted')
