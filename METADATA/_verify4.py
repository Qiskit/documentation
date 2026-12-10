import json
import re
import subprocess
import sys
import yaml

names = open(sys.argv[1], encoding='utf-8-sig').read().split()
files = [f'docs/guides/{n}' for n in names]

status = subprocess.run(['git', 'status', '--short', '--', 'docs'], capture_output=True, text=True).stdout.split('\n')
changed = {l[3:].strip() for l in status if l.strip()}
print('files in this batch not changed:', sorted(set(files) - changed) or 'none')
print('changed files in docs/ overall:', len(changed))

END = re.compile(r'\n*\{/\*\n(# Related Information \(RECOMMENDED\)\n.*?)\n\*/\}\n*\Z', re.S)
FM = re.compile(r'---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)', re.S)
bad = 0
for f in files:
    new = open(f, 'rb').read().decode('utf-8')
    old = subprocess.run(['git', 'show', f'HEAD:{f}'], capture_output=True).stdout.decode('utf-8')
    problems = []
    if f.endswith('.ipynb'):
        n, o = json.loads(new), json.loads(old)
        md = [i for i, c in enumerate(n['cells']) if c['cell_type'] == 'markdown']
        first, last = md[0], md[-1]
        ntext, otext = ''.join(n['cells'][first]['source']), ''.join(o['cells'][first]['source'])
        nm, om = FM.match(ntext), FM.match(otext)
        top = yaml.safe_load(nm.group(1))
        oldfm = yaml.safe_load(om.group(1))
        lt = ''.join(n['cells'][last]['source'])
        e = END.search(lt)
        end = yaml.safe_load(e.group(1)) if e else {}
        # compare: other cells and metadata, first cell body, last cell body
        a, b = json.loads(new), json.loads(old)
        for c in (a, b):
            c['cells'][first]['source'] = c['cells'][last]['source'] = None
        if a != b:
            problems.append('OTHER CELLS/METADATA CHANGED')
        if ntext[nm.end():] != otext[om.end():] and first != last:
            problems.append('FIRST CELL BODY CHANGED')
        olt = ''.join(o['cells'][last]['source'])
        if first != last and (lt[:e.start()] if e else lt) != olt:
            problems.append('LAST CELL BODY CHANGED')
        body_ok = True
    else:
        nt, ot = new.replace('\r\n', '\n'), old.replace('\r\n', '\n')
        nm, om = FM.match(nt), FM.match(ot)
        top, oldfm = yaml.safe_load(nm.group(1)), yaml.safe_load(om.group(1))
        body = nt[nm.end():]
        e = END.search(body)
        end = yaml.safe_load(e.group(1)) if e else {}
        body = body[:e.start()] if e else body
        if body.strip('\n') != ot[om.end():].strip('\n'):
            problems.append('BODY CHANGED')
    if top.get('title') != oldfm.get('title') or top.get('description') != oldfm.get('description'):
        problems.append('title/description changed')
    for k, v in oldfm.items():
        if k not in ('title', 'description') and top.get(k) != v:
            problems.append(f'existing key {k} not kept')
    if 'related_docs' in top or 'prerequisites' in top:
        problems.append('related info at top')
    if len(re.findall(r'^# Related Information', new, re.M)) > 1:
        problems.append('duplicate related block')
    if problems:
        bad += 1
    extra = [k for k in top if k not in ('title', 'description', 'keywords', 'category', 'creation_date', 'content_features',
                                          'reading_time', 'completion_time', 'summary', 'learning_outcomes', 'next_steps',
                                          'qpu_usage_estimate')]
    print(f'{f.split("/")[-1]:40} {str(top["category"]):42} rt={top.get("reading_time") or top.get("completion_time")!s:7} '
          f'related={len(end.get("related_docs") or []):2} prereq={len(end.get("prerequisites") or [])} '
          f'requires_qpu={top["content_features"]["requires_qpu"]}'
          f'{"  EXTRA KEYS " + str(extra) if extra else ""}{"  PROBLEMS " + str(problems) if problems else ""}')
print('files with problems:', bad)
