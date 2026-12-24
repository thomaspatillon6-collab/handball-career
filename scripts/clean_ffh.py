import json,re,os,sys,unicodedata
from pathlib import Path
src=Path("ffh-candidate-data.json")
if not src.exists(): sys.exit("Missing candidate data")
data=json.loads(src.read_text())
def norm(s):
 s=unicodedata.normalize("NFKD",str(s)).encode("ascii","ignore").decode().lower()
 return re.sub(r"[^a-z0-9]+"," ",s).strip()
reject=re.compile(r"\b(feminin|feminine|fille|filles|dame|dames|women|jeune|jeunes|junior|cadet|cadette|minime|benjamin|ecole|loisir|mixte|veteran|beach|coupe|tournoi|trophee|u ?(?:9|10|11|12|13|14|15|16|17|18|19|20|21)|m ?(?:9|10|11|12|13|14|15|16|17|18|19|20|21)|f ?(?:9|10|11|12|13|14|15|16|17|18|19|20|21))\b")
male=re.compile(r"\b(masculin|masculine|homme|hommes|senior|seniors|starligue|proligue)\b")
clean=[]; excluded=[]; review=[]
for pool in data:
 meta=" ".join(str(pool.get(k,"")) for k in ("title","championship","source"))
 n=norm(meta)
 if reject.search(n): excluded.append({"source":pool.get("source"),"reason":"excluded category"});continue
 # Unlabelled pools must not be asserted male without independent evidence.
 if not male.search(n):
  review.append({"source":pool.get("source"),"reason":"senior male category unverified"});continue
 teams=[]; seen=set()
 for team in pool.get("teams",[]):
  name=str(team.get("name","")).strip()
  if not name or norm(name) in seen: continue
  seen.add(norm(name));teams.append(team)
 if teams: clean.append({**pool,"teams":teams})
 else: review.append({"source":pool.get("source"),"reason":"empty pool"})
report={"candidate_pools":len(data),"accepted_pools":len(clean),"accepted_team_entries":sum(len(p["teams"]) for p in clean),"excluded_pools":len(excluded),"review_pools":len(review),"complete":len(review)==0,"excluded":excluded,"manual_review":review}
Path("ffh-clean-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
Path("ffh-clean-data.json").write_text(json.dumps(clean,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in report.items() if not isinstance(v,list)},ensure_ascii=False))
if review: print("Review required; dataset NOT certified complete")
