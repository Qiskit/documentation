import pathlib


def edit(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8-sig')
    for old, new in pairs:
        assert s.count(old) == 1, f'{path}: expected one match for {old[:50]!r}, found {s.count(old)}'
        s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')


NEW_METHODS = '''    @staticmethod
    def _merge_front_matter(generated: str, existing: Optional[str]) -> str:
        """Combine generated front matter with the existing front matter body.
        
        Existing keys other than title and description are kept as they are. If the script would
        also generate one of those keys, the existing value wins, so no key is duplicated.
        """
        key_re = re.compile(r'([A-Za-z_][\\w-]*)\\s*:')
        blocks: List[List] = []  # [key, [lines]]
        for line in (existing or '').split('\\n'):
            line = line.rstrip('\\r')
            match = key_re.match(line)
            if match:
                blocks.append([match.group(1), [line]])
            elif blocks:
                blocks[-1][1].append(line)
        extras = [(key, lines) for key, lines in blocks if key not in ('title', 'description')]
        for _, lines in extras:
            while lines and not lines[-1].strip():
                lines.pop()
        if not extras:
            return generated
        
        kept_keys = {key for key, _ in extras}
        out: List[str] = []
        skipping = False
        for line in generated.rstrip('\\n').split('\\n'):
            match = key_re.match(line)
            if match:
                skipping = match.group(1) in kept_keys
            elif not line.startswith((' ', '\\t')):
                skipping = False  # blank line, comment, or the closing ---
            if not skipping:
                out.append(line)
        
        closing = out.pop()  # the closing ---
        out.append('')
        for _, lines in extras:
            out.extend(lines)
        out.append(closing)
        return '\\n'.join(out) + '\\n'
    
    def update_file(self, file_path: Path) -> None:
        """Replace the front matter of a .md/.mdx file, or of a notebook's first markdown cell, in place."""
        analysis = self.analyze_file(file_path)
        generated = self.generate_metadata(file_path, analysis)
        raw = file_path.read_bytes().decode('utf-8')  # decoded as bytes so line endings are kept as they are
        
        if file_path.suffix == '.ipynb':
            new_raw = self._update_notebook_text(raw, generated)
        else:
            nl = '\\r\\n' if '\\r\\n' in raw else '\\n'
            match = re.match(r'---[ \\t]*\\r?\\n(.*?)\\r?\\n---[ \\t]*(?:\\r?\\n|\\Z)', raw, re.DOTALL)
            front_matter = self._merge_front_matter(generated, match.group(1) if match else None).replace('\\n', nl)
            new_raw = front_matter + (raw[match.end():] if match else nl + raw)
        
        file_path.write_bytes(new_raw.encode('utf-8'))
        print(f"[OK] Updated {file_path} ({analysis['category']})")
    
    def _update_notebook_text(self, raw: str, generated: str) -> str:
        """Return the notebook JSON text with the first markdown cell's front matter replaced.
        
        Only that cell's source array is rewritten, so the rest of the file is left untouched.
        """
        notebook = json.loads(raw)
        cell_index = next((i for i, c in enumerate(notebook['cells']) if c.get('cell_type') == 'markdown'), None)
        if cell_index is None:
            raise ValueError('notebook has no markdown cell')
        old_source = notebook['cells'][cell_index]['source']
        if not isinstance(old_source, list):
            raise ValueError('first markdown cell source is not a list of lines')
        
        # Locate that cell's source array in the raw text
        cell_start = re.search(r'"cell_type"\\s*:\\s*"markdown"', raw)
        source_key = re.compile(r'"source"\\s*:\\s*\\[').search(raw, cell_start.end())
        start = source_key.end() - 1
        parsed, end = json.JSONDecoder().raw_decode(raw, start)
        if parsed != old_source:
            raise ValueError('could not locate the first markdown cell in the notebook text')
        
        text = ''.join(old_source)
        match = re.match(r'---[ \\t]*\\n(.*?)\\n---[ \\t]*(?:\\n|\\Z)', text, re.DOTALL)
        front_matter = self._merge_front_matter(generated, match.group(1) if match else None)
        new_text = front_matter + (text[match.end():] if match else '\\n' + text)
        parts = new_text.split('\\n')
        new_source = [p + '\\n' for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
        
        # Re-serialize the array with the file's own indentation
        old_array = raw[start:end]
        lead = re.match(r'\\[(\\s*)"', old_array).group(1)
        trail = re.search(r'(\\s*)\\]\\Z', old_array).group(1)
        new_array = '[' + lead + (',' + lead).join(json.dumps(l, ensure_ascii=False) for l in new_source) + trail + ']'
        new_raw = raw[:start] + new_array + raw[end:]
        
        # Safety check: only the first markdown cell's source may have changed
        notebook['cells'][cell_index]['source'] = new_source
        if json.loads(new_raw) != notebook:
            raise ValueError('internal error: notebook changed outside the first markdown cell')
        return new_raw
    
    def batch_process(self, directory: Path, pattern: str = "*.md*"):'''

MAIN_BLOCK = '''    generator = MetadataGenerator()
    
    if sys.argv[1] == '--update':
        files = [Path(a) for a in sys.argv[2:]]
        if not files:
            print("Usage: python add_metadata.py --update <file_path> [<file_path> ...]")
            sys.exit(1)
        for file_path in files:
            if not file_path.exists():
                print(f"[ERROR] File not found: {file_path}")
                continue
            try:
                generator.update_file(file_path)
            except Exception as e:
                print(f"[ERROR] Could not update {file_path}: {e}")
        return
    
'''

edit('METADATA/add_metadata.py', [
    ('    def batch_process(self, directory: Path, pattern: str = "*.md*"):', NEW_METHODS),
    ('    generator = MetadataGenerator()\n    \n', MAIN_BLOCK),
    (
        '    python add_metadata.py --batch <directory_path> [--pattern <glob>]\n"""',
        '    python add_metadata.py --batch <directory_path> [--pattern <glob>]\n'
        '    python add_metadata.py --update <file_path> [<file_path> ...]\n"""',
    ),
    (
        '        print("  python add_metadata.py --batch docs/guides --pattern \'*.ipynb\'")\n',
        '        print("  python add_metadata.py --batch docs/guides --pattern \'*.ipynb\'")\n'
        '        print("  python add_metadata.py --update docs/guides/hello-world.ipynb")\n',
    ),
])
print('patched OK')
