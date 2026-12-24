from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from collections import deque
import re,json,os
ROOT='https://www.ffhandball.fr/competitions/saison-2026-2027-22/'
queue=deque((ROOT+x+'/',x,'National' if x=='national' else '') for x in ('national','regional','departemental'))
queue.extend([(ROOT+'departemental/1ere-division-masculine-territoriale-32514/poule-190936/classements/','departemental','Comité des Bouches-du-Rhône'),(ROOT+'departemental/2eme-division-masculine-territoriale-32515/poule-190938/classements/','departemental','Comité des Bouches-du-Rhône')])
seen=set(); records={}; errors=[]; catalogue={}; missing=[]
def save():
 for n,d in [('ffh-full-candidates.json',list(records.values())),('ffh-full-audit.json',{'visited':len(seen),'remaining':len(queue),'pools':len(records),'errors':errors,'catalogue':catalogue,'unresolved':missing})]:
  with open(n+'.tmp','w') as f:json.dump(d,f,ensure_ascii=False)
  os.replace(n+'.tmp',n)
def enqueue(u,level,territory):
 u=urljoin(ROOT,u).split('?')[0].split('#')[0].rstrip('/')+'/'
 if not u.startswith(ROOT+level+'/'):return
 seg=u[len(ROOT):].strip('/').split('/')
 if len(seg)==2 or (len(seg)>=3 and re.fullmatch(r'poule-\d+',seg[2])):
  if len(seg)>=3:u=ROOT+'/'.join(seg[:3])+'/classements/'
  if u not in seen:queue.append((u,level,territory))
def scan(page,level,territory):
 soup=BeautifulSoup(page.content(),'html.parser')
 for a in soup.select('a[href],option[value],[data-href],[data-url]'):
  for k in ('href','value','data-href','data-url'):
   v=a.get(k,'')
   if '/competitions/' in v:enqueue(urljoin(page.url,v),level,territory)
 # Also discover serialized pool URLs embedded in page scripts.
 for v in re.findall(r'[/]competitions[/]saison-2026-2027-22[/][a-z0-9/-]+',page.content().replace('\\/','/')):
  enqueue(v,level,territory)
 return soup
def capture(page,level,territory):
 soup=scan(page,level,territory)
 m=re.search(r'/([^/]+)/(poule-\d+)/',page.url)
 if not m:return
 slug,pid=m.groups(); teams={}
 for table in soup.select('table'):
  rows=table.select('tr')
  if not rows:continue
  headers=[x.get_text(' ',strip=True).lower() for x in rows[0].select('th,td')]
  idx=next((i for i,h in enumerate(headers) if re.search('club|équipe|equipe',h)),None)
  if idx is None:continue
  for row in rows[1:]:
   cells=row.select('td')
   if len(cells)<=idx:continue
   n=cells[idx].get_text(' ',strip=True)
   if not n:continue
   r=re.search(r'\s+-\s*(\d+)$',n)
   teams[n]={'name':n,'club':n[:r.start()].strip() if r else n,'rank':int(r.group(1))+1 if r else 1}
 if teams:records[pid]={'source':ROOT+level+'/'+slug+'/'+pid+'/classements/','level':level,'territory':territory,'championship':slug,'pool_id':pid,'title':' '.join(x.get_text(' ',strip=True) for x in soup.select('h1,h2,h3')),'teams':list(teams.values())}
def selectors(page,level,territory):
 # Enumerate visible controls by locating the selector labels and their nearest button container.
 for label in ('Sélectionner une phase','Sélectionner une poule'):
  loc=page.get_by_text(label,exact=True)
  if not loc.count():continue
  try:
   box=loc.first.locator('..')
   buttons=box.get_by_role('button')
   if not buttons.count():box=box.locator('..');buttons=box.get_by_role('button')
   if not buttons.count():missing.append({'url':page.url,'selector':label});continue
   buttons.first.click(timeout=3000)
   page.wait_for_timeout(200)
   choices=box.get_by_role('button').all_text_contents()
   catalogue.setdefault(page.url,{})[label]=choices
   scan(page,level,territory)
   origin=page.url
   for choice in dict.fromkeys(x.strip() for x in choices if x.strip()):
    try:
     page.goto(origin,wait_until='domcontentloaded',timeout=30000)
     loc2=page.get_by_text(label,exact=True).first.locator('..')
     if not loc2.get_by_role('button').count():loc2=loc2.locator('..')
     loc2.get_by_role('button').first.click(timeout=3000)
     loc2.get_by_role('button',name=choice,exact=True).last.click(timeout=3000)
     page.wait_for_timeout(500)
     scan(page,level,territory)
     enqueue(page.url,level,territory)
     capture(page,level,territory)
    except Exception as e:missing.append({'url':origin,'choice':choice,'error':str(e)})
  except Exception as e:missing.append({'url':page.url,'selector':label,'error':str(e)})
with sync_playwright() as p:
 browser=p.chromium.launch();page=browser.new_page(locale='fr-FR')
 while queue:
  url,level,territory=queue.popleft()
  if url in seen:continue
  seen.add(url)
  parts=url[len(ROOT):].strip('/').split('/')
  if len(parts)==2 and parts[1].startswith('o-'):territory=parts[1]
  try:
   page.goto(url,wait_until='domcontentloaded',timeout=35000);page.wait_for_timeout(300)
   scan(page,level,territory)
   if '/poule-' in page.url:
    capture(page,level,territory)
    selectors(page,level,territory)
   elif len(parts)==2 and not parts[1].startswith('o-'):
    selectors(page,level,territory)
  except Exception as e:errors.append({'url':url,'error':str(e)})
  save()
  print(len(seen),len(queue),len(records),url,flush=True)
 browser.close()
save()
