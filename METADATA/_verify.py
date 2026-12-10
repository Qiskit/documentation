import json
import re
import subprocess
import sys
import yaml

sys.path.insert(0, 'METADATA')
from add_metadata import MetadataGenerator

files = [
    'docs/guides/error-mitigation-and-suppression-techniques.mdx',
    'docs/ibm-quantum-platform/access-groups.mdx',
    'docs/managed-workflows/deploy-first-managed-workflow.ipynb',
    'docs/qiskit/build-noise-models.ipynb',
    'docs/tutorials/classical-shadows.ipynb',
]


def head(path):
    return subprocess.run(['git', 'show', f'HEAD:{path}'], capture_output=True).stdout


print('--- 1. Real files: front matter parses; everything else unchanged; line endings kept')
for f in files:
    new = open(f, 'rb').read()
    old = head(f)
    if f.endswith('.ipynb'):
        n, o = json.loads(new), json.loads(old)
        first = next(i for i, c in enumerate(n['cells']) if c['cell_type'] == 'markdown')
        src = ''.join(n['cells'][first]['source'])
        fm = yaml.safe_load(re.match(r'---\n(.*?)\n---', src, re.S).group(1))
        osrc = ''.join(o['cells'][first]['source'])
        rest_same = src[re.match(r'---\n(.*?)\n---\n', src, re.S).end():] == osrc[re.match(r'---\n(.*?)\n---\n', osrc, re.S).end():]
        n['cells'][first]['source'] = o['cells'][first]['source'] = None
        others_same = n == o
        what = f'other cells/metadata identical: {others_same}, rest of first cell identical: {rest_same}'
    else:
        t, ot = new.decode(), old.decode()
        fm = yaml.safe_load(re.match(r'---\r?\n(.*?)\r?\n---', t, re.S).group(1))
        body = t[re.match(r'---\r?\n(.*?)\r?\n---\r?\n', t, re.S).end():]
        obody = ot[re.match(r'---\r?\n(.*?)\r?\n---\s*?\r?\n', ot, re.S).end():]
        what = f'body identical: {body.strip() == obody.strip()}'
    lone_lf = len(re.findall(rb'(?<!\r)\n', new)); crlf = new.count(b'\r\n')
    old_lone = len(re.findall(rb'(?<!\r)\n', old)); old_crlf = old.count(b'\r\n')
    print(f'{f.split("/")[-1]:48} yaml ok, category={fm["category"]}; {what}; CRLF {old_crlf}->{crlf}, LF-only {old_lone}->{lone_lf}')

print('--- 2. Merge test: extra keys in existing front matter are kept')
g = MetadataGenerator()
generated = (
    '---\n# Core Metadata (REQUIRED)\ntitle: "T"\ndescription: "D"\nkeywords: ["a"]\n'
    'category: ["Guides"]\ncreation_date: "2026-01-01"\n\n# Related Information (RECOMMENDED)\n'
    'related_docs:\n  - "/docs/x"\n\n# Content Features\ncontent_features:\n  interactive: false\n'
    '  requires_qpu: false\n\n# Reading Time\nreading_time: "3 min"\n---\n'
)
existing = (
    'title: Old title\ndescription: Old description\nin_page_toc_max_heading_level: 3\n'
    'notebook_path: docs/x.ipynb\nprerequisites:\n  - "Know X"\n  - "Know Y"\nkeywords: ["mine", "kept"]\n'
    'multi: |\n  line one\n  line two\n'
)
merged = g._merge_front_matter(generated, existing)
print(merged)
d = yaml.safe_load(merged.split('---')[1])
assert d['title'] == 'T' and d['description'] == 'D'
assert d['in_page_toc_max_heading_level'] == 3 and d['notebook_path'] == 'docs/x.ipynb'
assert d['prerequisites'] == ['Know X', 'Know Y'] and d['keywords'] == ['mine', 'kept']
assert d['multi'] == 'line one\nline two\n'
assert merged.count('keywords:') == 1
assert g._merge_front_matter(generated, 'title: a\ndescription: b\n') == generated
print('merge assertions passed')
