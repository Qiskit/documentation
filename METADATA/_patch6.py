import json
import pathlib
import sys
import yaml

sys.path.insert(0, 'METADATA')
from add_metadata import MetadataGenerator


def edit(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8-sig')
    for old, new in pairs:
        assert s.count(old) == 1, f'{path}: expected one match for {old[:50]!r}, found {s.count(old)}'
        s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')


# ---- merge test: extra keys, a key the script also generates, a comment, a multi-line value ----
g = MetadataGenerator()
generated = (
    '---\n# Core Metadata (REQUIRED)\ntitle: "T"\ndescription: "D"\nkeywords: ["a"]\n'
    'category: ["Guides"]\ncreation_date: "2026-01-01"\n\n# Content Features\ncontent_features:\n'
    '  interactive: false\n  requires_qpu: false\n\n# Reading Time\nreading_time: "3 min"\n---\n'
)
existing = (
    'title: Old title\ndescription: Old description\nin_page_toc_max_heading_level: 3\n'
    '# my own comment\nnotebook_path: docs/x.ipynb\nkeywords: ["mine", "kept"]\n'
    'multi: |\n  line one\n  line two\n'
)
merged = g._merge_front_matter(generated, existing)
d = yaml.safe_load(merged.split('---')[1])
assert d['title'] == 'T' and d['description'] == 'D'
assert d['in_page_toc_max_heading_level'] == 3 and d['notebook_path'] == 'docs/x.ipynb'
assert d['keywords'] == ['mine', 'kept'] and merged.count('keywords:') == 1
assert d['multi'] == 'line one\nline two\n'
assert merged.count('# Content Features') == 1 and merged.count('# Reading Time') == 1
assert g._merge_front_matter(generated, 'title: a\ndescription: b\n') == generated
print('merge assertions passed')

# ---- templates: related information moves to the end ----
edit('METADATA/metadata-template-markdown.mdx', [
    (
        '\n# Related Information (RECOMMENDED)\nrelated_docs:\n  - "/docs/guides/related-doc-1"\n'
        '  - "https://example.com/external-link"\nprerequisites:   # omit this tag if the file has no prerequisites\n'
        '  - "prerequisite-1"\n  - "prerequisite-2"\n',
        '',
    ),
    (
        'Your content goes here...\n',
        'Your content goes here...\n\n'
        '{/*\n# Related Information (RECOMMENDED)\nrelated_docs:\n  - "/docs/guides/related-doc-1"\n'
        '  - "https://example.com/external-link"\nprerequisites:   # omit this tag if the file has no prerequisites\n'
        '  - "prerequisite-1"\n  - "prerequisite-2"\n*/}\n',
    ),
])

nb_path = pathlib.Path('METADATA/metadata-template-notebook.ipynb')
nb = json.loads(nb_path.read_text(encoding='utf-8-sig'))
src = nb['cells'][0]['source']
start = src.index('# Related Information (RECOMMENDED)\n')
end = src.index('# Content Features\n')
related = src[start:end]
nb['cells'][0]['source'] = src[:start] + src[end:]
# the related block becomes a final markdown cell, wrapped in an MDX comment
rel_lines = [l for l in related if l.strip()]
nb['cells'].append({
    'cell_type': 'markdown',
    'metadata': {},
    'source': ['{/*\n'] + rel_lines + ['*/}'],
})
nb_path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
print('templates patched')

# ---- docs ----
edit('METADATA/SCRIPT_USAGE.md', [
    (
        '# Related Information (RECOMMENDED)\nrelated_docs:\n  - "..."\nprerequisites:      # only if the file has a Prerequisites section\n  - "..."\n\n# Content Features\ncontent_features:\n  interactive: false',
        '# Content Features\ncontent_features:\n  interactive: false',
    ),
    (
        '# Reading Time\nreading_time: "8 min"\n---\n```\n',
        '# Reading Time\nreading_time: "8 min"\n---\n```\n\nAt the end of the file (or of the last markdown cell of a notebook), the script adds:\n\n'
        '```text\n{/*\n# Related Information (RECOMMENDED)\nrelated_docs:\n  - "..."\nprerequisites:      # only if the file has a Prerequisites section\n  - "..."\n*/}\n```\n',
    ),
])
edit('METADATA/README.md', [
    (
        '### Related Information (RECOMMENDED)\n',
        '### Related Information (RECOMMENDED)\n\n'
        'This block goes at the **end of the file** (in the last markdown cell of a notebook), inside an MDX comment '
        '(`{/* ... */}`) so it is not rendered. It is not part of the front matter at the top of the file.\n',
    ),
])
edit('METADATA/SCRIPT_USAGE.md', [
    (
        '- `title` and `description` are kept from the existing front matter.\n',
        '- `title` and `description` are kept from the existing front matter.\n'
        '- `related_docs` and `prerequisites` are written in a separate block at the **end of the file** (the last '
        'markdown cell of a notebook), inside an MDX comment `{/* ... */}`. They are not in the front matter at the '
        'top. Re-running the command replaces that block; it never adds a second one.\n',
    ),
])
print('docs patched')
