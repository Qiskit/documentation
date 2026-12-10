import pathlib


def edit(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8-sig')
    for old, new in pairs:
        assert s.count(old) == 1, f'{path}: expected one match for {old[:50]!r}, found {s.count(old)}'
        s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')


edit('METADATA/SCRIPT_USAGE.md', [(
    '## What the Script Generates\n',
    '### 3. Update the Files in Place\n\n'
    '```bash\n'
    'python METADATA/add_metadata.py --update <file_path> [<file_path> ...]\n'
    '```\n\n'
    'Instead of writing a `-metadata.txt` file, this replaces the front matter in the file itself:\n\n'
    '- `.md` / `.mdx`: the front matter block at the top of the file.\n'
    '- `.ipynb`: the front matter at the top of the first markdown cell. Only that cell\'s text changes; the rest of '
    'the notebook is left exactly as it was.\n'
    '- `title` and `description` are kept from the existing front matter.\n'
    '- Any other existing key (for example `in_page_toc_max_heading_level`) is kept and moved to the end of the '
    'front matter. If the script would also generate that key, the existing value wins.\n'
    '- Line endings (CRLF or LF) are preserved.\n'
    '- If the file has no front matter, a new block is added at the top.\n\n'
    'Review the result with `git diff` before committing.\n\n'
    '## What the Script Generates\n',
)])
edit('METADATA/README.md', [(
    '# Batch process\npython METADATA/add_metadata.py --batch docs/guides --pattern "*.ipynb"\n```\n',
    '# Batch process\npython METADATA/add_metadata.py --batch docs/guides --pattern "*.ipynb"\n\n'
    '# Replace the front matter in the file itself\n'
    'python METADATA/add_metadata.py --update docs/guides/hello-world.ipynb\n```\n',
)])
print('docs patched')
