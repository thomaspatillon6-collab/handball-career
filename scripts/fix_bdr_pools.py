import json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
data=json.loads(Path('ffh-data.json').read_text())
root='https://www.ffhandball.fr/competitions/saison-2026-2027-22/departemental/'
territory='o-comite-des-bouches-du-rhone-43'
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page()
 for slug,ids in [('1ere-division-masculine-territoriale-32514',[190934,190935,190936]),('2eme-division-masculine-territoriale-32515',[190937,190938,190939])]:
  for letter,i in zip('ABC',ids):
   pid='poule-'+str(i);url=root+slug+'/'+pid+'/classements/'
   page.goto(url,wait_until='domcontentloaded');page.wait_for_timeout(500)
   assert '/'+pid+'/' in page.url, (url,page.url)
   soup=BeautifulSoup(page.content(),'html.parser');teams={}
   for table in soup.select('table'):
    rows=table.select('tr')
    if not rows:continue
    headers=[x.get_text(' ',strip=True).lower() for x in rows[0].select('th,td')]
    idx=next((j for j,h in enumerate(headers) if re.search('club|équipe|equipe',h)),None)
    if idx is None:continue
    for row in rows[1:]:
     cells=row.select('td')
     if len(cells)<=idx:continue
     n=cells[idx].get_text(' ',strip=True)
     if not n:continue
     m=re.search(r'\s+-\s*(\d+)$',n)
     teams[n]={'name':n,'club':n[:m.start()].strip() if m else n,'rank':int(m.group(1))+1 if m else 1}
   assert teams,(url,'no teams')
   title=' '.join(x.get_text(' ',strip=True) for x in soup.select('h1,h2,h3'))
   assert 'MASCULINE TERRITORIALE' in title.upper(),title
   data=[x for x in data if x['pool_id']!=pid]
   data.append(dict(source=url,level='departemental',territory=territory,championship=slug,pool_id=pid,pool_name='Poule '+letter,title=title,teams=list(teams.values())))
   print(slug,letter,pid,list(teams),flush=True)
 b.close()
Path('ffh-data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
