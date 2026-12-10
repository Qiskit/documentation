import re
import subprocess
import sys
import yaml

names = open(sys.argv[1], encoding='utf-8-sig').read().split()
files = [f'docs/guides/{n}' for n in names]

changed = subprocess.run(['git', 'status', '--short', '--', 'docs'], capture_output=True, text=True).stdout.split('\n')
changed = {l[3:].strip() for l in changed if l.strip()}
expected = set(files) | {
    'docs/ibm-quantum-platform/access-groups.mdx', 'docs/managed-workflows/deploy-first-managed-workflow.ipynb',
    'docs/qiskit/build-noise-models.ipynb', 'docs/tutorials/classical-shadows.ipynb',
}
print('unexpected changed files in docs/:', sorted(changed - expected) or 'none')
print('files not changed:', sorted(set(files) - changed) or 'none')

END = re.compile(r'\n*\{/\*\n(# Related Information \(RECOMMENDED\)\n.*?)\n\*/\}\n*\Z', re.S)
bad = 0
stats = {'with_related': 0, 'with_prereqs': 0, 'no_related_links': 0}
for f in files:
    new = open(f, 'rb').read().decode('utf-8').replace('\r\n', '\n')
    old = subprocess.run(['git', 'show', f'HEAD:{f}'], capture_output=True).stdout.decode('utf-8').replace('\r\n', '\n')
    m = re.match(r'---\n(.*?)\n---\n', new, re.S)
    om = re.match(r'---[ \t]*\n(.*?)\n---[ \t]*\n', old, re.S)
    top = yaml.safe_load(m.group(1))
    body = new[m.end():]
    e = END.search(body)
    end = yaml.safe_load(e.group(1)) if e else {}
    body = body[:e.start()] if e else body
    obody = old[om.end():]
    oldfm = yaml.safe_load(om.group(1))
    problems = []
    if body.strip('\n') != obody.strip('\n'):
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
    if end.get('related_docs'):
        stats['with_related'] += 1
    else:
        stats['no_related_links'] += 1
    if end.get('prerequisites'):
        stats['with_prereqs'] += 1
    if problems:
        bad += 1
    extra = [k for k in top if k not in ('title', 'description', 'keywords', 'category', 'creation_date', 'content_features', 'reading_time')]
    print(f'{f.split("/")[-1]:48} {top["category"]}  reading_time={top.get("reading_time")}  related={len(end.get("related_docs") or [])}'
          f'{"  EXTRA KEYS " + str(extra) if extra else ""}{"  PROBLEMS " + str(problems) if problems else ""}')
print('files with problems:', bad)
print(stats)
