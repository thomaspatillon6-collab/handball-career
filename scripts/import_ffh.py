from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from collections import deque
from urllib.parse import urljoin,urlsplit
import json,re,os
ROOT='https://www.ffhandball.fr/competitions/saison-2026-2027-22/'
queue=deque((ROOT+x+'/',x,'National' if x=='national' else '') for x in ('national','regional','departemental'))
seen=set(); records={}; errors=[]; empty=[]; excluded=[]
def save():
    report={'pages':len(seen),'remaining':len(queue),'pools':len(records),'team_rows':sum(len(r['teams']) for r in records.values()),'errors':errors,'empty_pools':empty,'excluded':excluded}
    for name,data in [('ffh-import-report.json',report),('ffh-candidate-data.json',list(records.values()))]:
        with open(name+'.tmp','w') as f: json.dump(data,f,ensure_ascii=False,indent=2)
        os.replace(name+'.tmp',name)
def eligible(slug):
    if re.search(r'feminin|feminine|butagaz|(?:^|-)(?:u|m|f)?(?:9|10|11|12|13|14|15|16|17|18|19|20|21)(?:-ans|[mf](?:-|$))|(?:^|-)u\d+|jeunes|loisir|mixte|coupe|tournoi|trophee|beach|ecole|veteran',slug): return False
    return True
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(locale='fr-FR')
    while queue:
        url,level,territory=queue.popleft()
        if url in seen: continue
        seen.add(url)
        try:
            page.goto(url,wait_until='domcontentloaded',timeout=45000)
            page.wait_for_timeout(700)
            soup=BeautifulSoup(page.content(),'html.parser')
            parts=url[len(ROOT):].strip('/').split('/')
            if len(parts)==2 and parts[1].startswith('o-'):
                territory=parts[1]
            for a in soup.select('a[href]'):
                link=urljoin(url,a['href']).split('#')[0].split('?')[0].rstrip('/')+'/'
                if not link.startswith(ROOT+level+'/'): continue
                seg=link[len(ROOT):].strip('/').split('/')
                if len(seg)==2:
                    slug=seg[1]
                    if slug.startswith('o-'):
                        if len(parts)==1: queue.append((link,level,slug))
                    elif len(parts)==1 or (len(parts)==2 and parts[1].startswith('o-')):
                        if eligible(slug): queue.append((link,level,territory))
                        else: excluded.append(link)
                elif len(parts)>=2 and len(seg)>=3 and seg[1]==parts[1] and re.fullmatch(r'poule-\d+',seg[2]):
                    if len(seg)==3 or (len(seg)==4 and seg[3]=='classements'):
                        target=ROOT+'/'.join(seg[:3])+'/classements/'
                        if target not in seen: queue.append((target,level,territory))
            if len(parts)==4 and parts[-1]=='classements':
                teams={}
                for table in soup.select('table'):
                    rows=table.select('tr')
                    if not rows: continue
                    headers=[x.get_text(' ',strip=True).lower() for x in rows[0].select('th,td')]
                    idx=next((i for i,h in enumerate(headers) if re.search(r'équipe|equipe|club',h)),None)
                    if idx is None: continue
                    for row in rows[1:]:
                        cells=row.select('td')
                        if len(cells)<=idx: continue
                        name=cells[idx].get_text(' ',strip=True)
                        if not name: continue
                        m=re.search(r'\s+-\s*(\d+)$',name)
                        teams[name]={'name':name,'club':name[:m.start()].strip() if m else name,'rank':int(m.group(1))+1 if m else 1}
                if teams:
                    records[url]={'source':url,'level':level,'territory':territory,'championship':parts[1],'pool_id':parts[2],'title':' '.join(x.get_text(' ',strip=True) for x in soup.select('h1,h2,h3')),'teams':list(teams.values())}
                else: empty.append(url)
            print('PAGE',len(seen),'QUEUE',len(queue),'POOLS',len(records),url,flush=True)
        except Exception as e: errors.append({'url':url,'error':str(e)})
        save()
    browser.close()
save()
print('RESULT',len(records),'pools',sum(len(r['teams']) for r in records.values()),'team rows',len(errors),'errors',len(empty),'empty pools',flush=True)
if not records: raise SystemExit('No pool standings extracted')
