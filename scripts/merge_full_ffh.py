import json,re,unicodedata
from pathlib import Path
old=json.loads(Path('ffh-data.json').read_text())
new=json.loads(Path('ffh-full-candidates.json').read_text())
def norm(s):return unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
def category(p):
 s=norm(p['championship'])
 s=re.sub(r'plus-de-(?:16|18)(?:-ans)?','senior',s)
 if re.search(r'feminin|feminine|butagaz|hand.?fauteuil|hand.?sourd|hand.?adapte|intercomite|interligue|selection|loisir|mixte|coupe|challenge|tournoi|amical|corporatif|corpo|beach|veteran|minihand|(?:^|-)(?:n[123]f|sf|dtf|prdf|fem|filles|dames)(?:-|$)|(?:^|-)\d+(?:ere|eme)?-?dtf(?:-|$)|(?:^|-)d[123]f\d*(?:-|$)|(?:^|-)\d{1,2}-f(?:-|$)|(?:^|-)u\d+|(?:^|-)(?:9|11|13|15|16|17|18|19|20|21)(?:-?(?:g|m|f|ans|masculins|feminins)(?:-|$)|-championnat)|depu\d+|moins-de|(?:^|-)cpe-|(?:^|-)c-dep|(?:^|-)ict-|(?:^|-)idr-',s):return 'excluded'
 if re.search(r'masculin|hommes|starligue|proligue|seniorgarcons|(?:^|-)(?:sm|sh|prdm|edm|masc)(?:-|$)|(?:^|-)\d+(?:ere|eme)?-?dtm(?:-|$)|(?:^|-)d[123]m\d*(?:-|$)|(?:^|-)d[123]masc(?:-|$)|(?:^|-)d[123]-masc(?:-|$)|(?:^|-)(?:prenationale|division|senior|nationale|excellence|honneur|regional[e]?)-m(?:-|$)',s):return 'accepted'
 return 'review'
merged={p['pool_id']:p for p in old}
review=[];excluded=[];added=[]
for p in new:
 k=p['pool_id']
 if k in merged:continue
 c=category(p)
 if c=='accepted':merged[k]=p;added.append(k)
 elif c=='excluded':excluded.append(k)
 else:review.append({'pool_id':k,'championship':p['championship'],'title':p.get('title'),'territory':p.get('territory')})
out=list(merged.values())
Path('ffh-data.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
report={'old':len(old),'discovered':len(new),'added':len(added),'total':len(out),'team_entries':sum(len(p['teams']) for p in out),'excluded':len(excluded),'review':len(review),'marignane':[(p['championship'],p['pool_id'],t['name']) for p in out for t in p['teams'] if 'marignane' in t['name'].lower()],'manual_review':review}
Path('ffh-merge-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='manual_review'},ensure_ascii=False))
