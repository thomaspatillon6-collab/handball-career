import json,re,unicodedata
from pathlib import Path
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
def norm(s):
 return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip()
female=re.compile(r'\b(feminins?|feminines?|filles?|dames?|women|fem|seniors? f)\b')
young=re.compile(r'\b(?:u|m|f|moins de) ?(?:9|10|11|12|13|14|15|16|17|18|19|20|21)\b|\b(?:9|10|11|12|13|14|15|16|17|18|19|20|21) ans\b|\b(jeunes?|juniors?|cadets?|minimes?|benjamins?|ecole|loisirs?|mixte|veterans?|coupe|tournoi|beach)\b')
male=re.compile(r'\b(masculins?|masculines?|hommes?|starligue|proligue|seniors? m|seniors? g)\b')
adult=re.compile(r'\b(seniors?|adultes?|plus de 16 ans|plus de 18 ans|prenational[e]?|excellence|honneur|division|nationale?|starligue|proligue)\b')
data=json.loads(Path('ffh-candidate-data.json').read_text())
prior=json.loads(Path('ffh-clean-report.json').read_text())
pending={p['source'] for p in prior['manual_review']}
accepted=json.loads(Path('ffh-clean-data.json').read_text())
excluded=prior['excluded']; unresolved=[]; audit=[]
def save():
 report={'accepted_pools':len(accepted),'accepted_team_entries':sum(len(p['teams']) for p in accepted),'excluded_pools':len(excluded),'review_pools':len(unresolved),'processed_review':len(audit),'complete':len(audit)==len(pending) and not unresolved,'manual_review':unresolved,'excluded':excluded,'audit':audit}
 Path('ffh-reviewed-data.json').write_text(json.dumps(accepted,ensure_ascii=False,indent=2))
 Path('ffh-review-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 return report
with sync_playwright() as p:
 browser=p.chromium.launch()
 page=browser.new_page(locale='fr-FR')
 for pool in data:
  url=pool['source']
  if url not in pending: continue
  evidence=[]
  try:
   page.goto(url,wait_until='domcontentloaded',timeout=45000)
   page.wait_for_timeout(500)
   soup=BeautifulSoup(page.content(),'html.parser')
   evidence=[x.get_text(' ',strip=True) for x in soup.select('h1,h2,.breadcrumb,[aria-label="breadcrumb"]')]
   meta=norm(' '.join([pool.get('championship',''),pool.get('title','')]+evidence))
   if female.search(meta) or young.search(meta):
    decision='excluded';excluded.append({'source':url,'reason':'category evidence','evidence':evidence})
   elif male.search(meta) and adult.search(meta):
    decision='accepted';accepted.append(pool)
   else:
    decision='unresolved';unresolved.append({'source':url,'evidence':evidence,'reason':'insufficient explicit category evidence'})
  except Exception as e:
   decision='error';unresolved.append({'source':url,'reason':str(e)})
  audit.append({'source':url,'decision':decision,'evidence':evidence})
  print(decision,url,repr(evidence),flush=True)
  save()
 browser.close()
print(json.dumps({k:v for k,v in save().items() if not isinstance(v,list)}),flush=True)
