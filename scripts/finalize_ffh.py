import json,re
from pathlib import Path
approved=set(map(str,[194463,195480,195755,190504,196003,193799,203512,203516,203520,194540,190105,190106,198043,193887,193893,193897,191655,191721,191661,190044,189142,195351,191755,191756,192514,193672,204552,191602]))
data=json.loads(Path('ffh-candidate-data.json').read_text())
report=json.loads(Path('ffh-review-report.json').read_text())
accepted=json.loads(Path('ffh-reviewed-data.json').read_text())
prior_accepted={p['source'] for p in accepted}
prior_excluded={p['source']:p for p in report['excluded']}
accepted=[]; excluded=[]; remaining=[]; added=[]
for p in data:
 slug=p['championship']; pid=p['pool_id'].removeprefix('poule-')
 age_slug=re.sub(r'plus-de-(?:16|18)-(?:m|masculins?)','senior-m',slug)
 if pid in approved:
  accepted.append(p);added.append(pid)
 elif pid == '202550' or re.search(r'hand.?fauteuil|hand.?sourd|hand.?adapte|intercomite|(?:^|-)ict-|(?:^|-)idr-|(?:^|-)ic-[fm]-|n3f|nationale-3f|(?:^|-)(?:sf|dtf|prdf|depf53)(?:-|$)|(?:^|-)\d+(?:eme|ere)?-dtf-|(?:^|-)\d+dtf-|(?:^|-)\d+-division-f-|(?:^|-)\d+ere-division-f-|(?:^|-)\d{1,2}-f-|plus-de-16-f|(?:^|-)(?:9|11|13|15|16|17|18|19)(?:-?(?:g|m|f|masculins|championnat|challenge|confirme|1er|ans)|-)|moins-de|moins-13|minihand|depu\d+|(?:^|-)\d{1,2}g-|plateau-7-9|match-amical|championnat-corpo|(?:^|-)cpe-|challenge-michel|feminin|feminine|butagaz|(?:^|-)(?:u|m|f)(?:9|11|13|15|16|17|18|19)(?:[mfg]|-|$)|(?:^|-)\d+(?:ere|eme)?-dtf|(?:^|-)challenge(?:-|$)|(?:^|-)amical(?:e|es|s)?(?:-|$)|corporatif|selection-territorial|(?:^|-)tour-territorial-ic|(?:^|-)coupe(?:-|$)|(?:^|-)tournoi(?:-|$)|(?:^|-)loisirs?(?:-|$)',age_slug):
  excluded.append({'source':p['source'],'reason':'requested category exclusion'})
 elif p['source'] in prior_excluded: excluded.append(prior_excluded[p['source']])
 elif p['source'] in prior_accepted: accepted.append(p)
 else: remaining.append({'source':p['source'],'title':p.get('title'),'territory':p.get('territory')})
out={'accepted_pools':len(accepted),'accepted_team_entries':sum(len(p['teams']) for p in accepted),'excluded_pools':len(excluded),'review_pools':len(remaining),'complete':not remaining,'approved_added':added,'approved_missing':sorted(approved-set(added)),'manual_review':remaining,'excluded':excluded}
Path('ffh-final-data.json').write_text(json.dumps(accepted,ensure_ascii=False,indent=2))
Path('ffh-final-report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False))
