from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent;E=R/'records/phase-b2/sol-final-rescue-20261207';H=R/'records/phase-b2/sol-fault-20261207'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n in ['tests-final.log','verification.json']:
    p=E/n
    if p.exists():
        with (E/('first-sandbox-'+n)).open('xb') as f:f.write(p.read_bytes())
for n in ['frozen-sol-bindings.json','pre-implementation-manifest.json']:
    with (E/n).open('xb') as f:f.write((H/n).read_bytes())
names=['adoption.json','fallback-precommitment.json','public-eligibility.json','spend-plan.proposed.json','frozen-sol-bindings.json','pre-implementation-manifest.json','baseline-lineage.json']
manifest=E/'proposal-manifest.json'
with manifest.open('x',encoding='utf-8') as f:json.dump({'files':{n:sha(E/n) for n in names}},f,indent=2)
p=R/'pubharness/qualification_j.py';s=p.read_text();import re
s=re.sub(r"MANIFEST_SHA256 = '[0-9a-f]+'",f"MANIFEST_SHA256 = '{sha(manifest)}'",s);p.write_text(s,encoding='utf-8')
p=R/'tests/test_qualification_j.py';s=p.read_text().replace('maximum_total_Sol_generation_posts_G_plus_H\'', 'maximum_total_Sol_generation_posts_G_plus_H_plus_J\'').replace('4.4639975100','4.6184768700').replace("ROOT/'pubharness/qualification_h.py'","ROOT/'pubharness/qualification_j.py'")
p.write_text(s,encoding='utf-8')
print('J preparation complete; no live access')
