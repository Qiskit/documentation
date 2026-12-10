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


def split_mdx(text):
    text = text.replace('\r\n', '\n')
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    top = yaml.safe_load(m.group(1))
    body = text[m.end():]
    b = re.search(r'\n*\{/\*\n(# Related Information \(RECOMMENDED\)\n.*?)\n\*/\}\n*\Z', body, re.S)
    end = yaml.safe_load(b.group(1)) if b else None
    return top, body[:b.start()] if b else body, end


print('--- 1. Top front matter has no related info; the end block has it; nothing else changed')
for f in files:
    new = open(f, 'rb').read()
    old = head(f)
    if f.endswith('.ipynb'):
        n, o = json.loads(new), json.loads(old)
        md = [i for i, c in enumerate(n['cells']) if c['cell_type'] == 'markdown']
        first, last = md[0], md[-1]
        ntext, otext = ''.join(n['cells'][first]['source']), ''.join(o['cells'][first]['source'])
        m = re.match(r'---\n(.*?)\n---\n', ntext, re.S)
        top = yaml.safe_load(m.group(1))
        lt = ''.join(n['cells'][last]['source'])
        b = re.search(r'\n*\{/\*\n(# Related Information \(RECOMMENDED\)\n.*?)\n\*/\}\Z', lt, re.S)
        end = yaml.safe_load(b.group(1))
        # compare everything except the two cells' text
        n_cmp, o_cmp = json.loads(new), json.loads(old)
        for c in (n_cmp, o_cmp):
            c['cells'][first]['source'] = c['cells'][last]['source'] = None
        others_same = n_cmp == o_cmp
        rest_first = ntext[m.end():] == otext[re.match(r'---\n(.*?)\n---\n', otext, re.S).end():]
        olt = ''.join(o['cells'][last]['source'])
        rest_last = (lt[:b.start()] == olt) if first != last else True
        ok = others_same and rest_first and rest_last
        detail = f'other cells identical={others_same}, first cell body identical={rest_first}, last cell body identical={rest_last}'
    else:
        top, body, end = split_mdx(new.decode())
        _, obody, _ = split_mdx(old.decode().replace('---\n', '---\n', 1) if old.decode().startswith('---') else old.decode())
        ob = old.decode().replace('\r\n', '\n')
        ob = ob[re.match(r'---\n(.*?)\n---\n', ob, re.S).end():]
        ok = body.strip() == ob.strip()
        detail = f'body identical={ok}'
    assert 'related_docs' not in top and 'prerequisites' not in top, 'related info leaked into top front matter'
    assert end and 'related_docs' in end
    print(f'{f.split("/")[-1]:48} top keys={list(top)}  end keys={list(end)}  {detail}')
    assert ok

print('--- 2. Merge/placement unit tests')
g = MetadataGenerator()
top, end = '---\ntitle: "T"\ndescription: "D"\nkeywords: ["a"]\n---\n', '{/*\n# Related Information (RECOMMENDED)\nrelated_docs:\n  - "/x"\nprerequisites:\n  - "P"\n*/}\n'
# an existing prerequisites key stays at the top and is not repeated at the end
assert 'prerequisites' not in g._related_block(end, {'prerequisites'})
assert 'related_docs' in g._related_block(end, {'prerequisites'})
# if every key is kept at the top, no end block at all
assert g._related_block('{/*\n# Related Information (RECOMMENDED)\nrelated_docs:\n  - "/x"\n*/}\n', {'related_docs'}) == ''
body, block = g._split_trailing_block('Hello\n\n' + end)
assert body == 'Hello' and 'related_docs' in block
assert g._split_trailing_block('Hello\n{/* a normal comment */}\n') == ('Hello\n{/* a normal comment */}\n', None)
print('unit tests passed')
