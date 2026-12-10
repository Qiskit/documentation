import pathlib

p = pathlib.Path('METADATA/add_metadata.py')
s = p.read_text(encoding='utf-8-sig')


def once(old, new):
    global s
    assert s.count(old) == 1, f'expected one match for {old[:60]!r}, found {s.count(old)}'
    s = s.replace(old, new)


def replace_between(start_marker, end_marker, new):
    global s
    assert s.count(start_marker) == 1, start_marker
    i = s.index(start_marker)
    j = s.index(end_marker, i)
    s = s[:i] + new + s[j:]


# --- analyze_file: ignore the trailing related-information block when reading content ---
once(
    "        text_content = re.sub(r'\\A\\s*---\\n.*?\\n---\\n', '', text_content, count=1, flags=re.DOTALL)\n",
    "        text_content = re.sub(r'\\A\\s*---\\n.*?\\n---\\n', '', text_content, count=1, flags=re.DOTALL)\n"
    "        # ... and the related-information block at the end of the file, so its links are not re-read\n"
    "        text_content, trailing_block = self._split_trailing_block(text_content)\n",
)
once(
    "        existing_title, existing_desc, existing_prereqs = self._extract_existing_metadata(front_matter_source)\n",
    "        existing_title, existing_desc, existing_prereqs = self._extract_existing_metadata(front_matter_source)\n"
    "        if not existing_prereqs and trailing_block:\n"
    "            existing_prereqs = self._extract_existing_metadata('---\\n' + trailing_block + '\\n---')[2]\n",
)

# --- generate_metadata: split into the top block and the end-of-file related block ---
replace_between(
    "    def generate_metadata(self, file_path: Path, analysis: Dict) -> str:",
    "    def process_file(",
    '''    def generate_metadata_parts(self, file_path: Path, analysis: Dict) -> Tuple[str, str]:
        """Generate (top, end): the front matter for the top of the file and the related-information
        block for the end of the file.
        
        Guides get core + content-feature blocks, plus reading_time.
        Tutorials get the tutorial blocks instead (completion_time, summary,
        learning_outcomes, next_steps, and qpu_usage_estimate when hardware is required).
        The end block holds related_docs and prerequisites, wrapped in an MDX comment so it is not rendered.
        """
        # Use existing title/description if available, otherwise use suggested
        title = analysis.get('existing_title') or analysis.get('suggested_title', 'TODO')
        description = analysis.get('existing_description') or analysis.get('suggested_description', 'TODO')
        is_tutorial = analysis['category'] == 'Tutorials'
        # Guides also get the top-level TOC section (if there is one) as an additional category value
        categories = [analysis['category']]
        if not is_tutorial and analysis.get('section'):
            categories.append(analysis['section'])
        
        lines = [
            '---',
            '# Core Metadata (REQUIRED)',
            f'title: "{self._q(title)}"',
            f'description: "{self._q(description)}"',
            f'keywords: {json.dumps(analysis["suggested_keywords"])}',
            f'category: {json.dumps(categories)}',
            f'creation_date: "{analysis["creation_date"]}"',
            '',
            '# Content Features',
            'content_features:',
            f'  interactive: {"true" if is_tutorial and analysis["interactive"] else "false"}',
            f'  requires_qpu: {"true" if is_tutorial and analysis["requires_qpu"] else "false"}',
        ]
        
        if not is_tutorial:
            lines += ['', '# Reading Time', f'reading_time: "{analysis["reading_time"]}"']
        else:
            lines += [
                '',
                '# Tutorial Metadata',
                f'completion_time: "{analysis["reading_time"]}"',
                f'summary: "{self._q(analysis["summary"])}"',
                'learning_outcomes:',
                self._format_yaml_list(analysis.get('learning_outcomes', []), '  - '),
                'next_steps:',
                '  - "TODO"',
            ]
            if analysis['requires_qpu']:
                lines.append(f'qpu_usage_estimate: "{self._q(analysis["estimated_qpu_time"])}"')
        lines.append('---')
        
        end = [
            '{/*',
            self.RELATED_MARKER,
            'related_docs:',
            self._format_yaml_list(analysis.get('related_docs', []), '  - '),
        ]
        if analysis.get('prerequisites'):
            end += ['prerequisites:', self._format_yaml_list(analysis['prerequisites'], '  - ')]
        end.append('*/}')
        return '\\n'.join(lines) + '\\n', '\\n'.join(end) + '\\n'
    
    def generate_metadata(self, file_path: Path, analysis: Dict) -> str:
        """Generate the full metadata text: the top block, then the block that goes at the end of the file."""
        top, end = self.generate_metadata_parts(file_path, analysis)
        return top + '\\n' + end
    
''',
)

# --- in-place update: top front matter + related block at the end ---
replace_between(
    "    @staticmethod\n    def _merge_front_matter",
    "    def batch_process(",
    '''    KEY_RE = re.compile(r'([A-Za-z_][\\w-]*)\\s*:')
    RELATED_MARKER = '# Related Information (RECOMMENDED)'
    
    @classmethod
    def _drop_keys(cls, lines: List[str], keys) -> List[str]:
        """Remove the top-level YAML keys in `keys` (with their indented continuation lines)."""
        out: List[str] = []
        skipping = False
        for line in lines:
            match = cls.KEY_RE.match(line)
            if match:
                skipping = match.group(1) in keys
            elif not line.startswith((' ', '\\t')):
                skipping = False  # blank line, comment, or a delimiter
            if not skipping:
                out.append(line)
        return out
    
    @classmethod
    def _extra_keys(cls, existing: Optional[str]) -> List[Tuple[str, List[str]]]:
        """Return the existing front matter keys other than title and description, with their lines."""
        blocks: List[List] = []  # [key, [lines]]
        for line in (existing or '').split('\\n'):
            line = line.rstrip('\\r')
            match = cls.KEY_RE.match(line)
            if match:
                blocks.append([match.group(1), [line]])
            elif blocks:
                blocks[-1][1].append(line)
        extras = [(key, lines) for key, lines in blocks if key not in ('title', 'description')]
        for _, lines in extras:
            while lines and not lines[-1].strip():
                lines.pop()
        return extras
    
    @classmethod
    def _merge_front_matter(cls, generated: str, existing: Optional[str]) -> str:
        """Combine generated front matter with the existing front matter body.
        
        Existing keys other than title and description are kept as they are. If the script would
        also generate one of those keys, the existing value wins, so no key is duplicated.
        """
        extras = cls._extra_keys(existing)
        if not extras:
            return generated
        lines = cls._drop_keys(generated.rstrip('\\n').split('\\n'), {key for key, _ in extras})
        closing = lines.pop()  # the closing ---
        lines.append('')
        for _, extra_lines in extras:
            lines.extend(extra_lines)
        lines.append(closing)
        return '\\n'.join(lines) + '\\n'
    
    @classmethod
    def _related_block(cls, end: str, kept_keys) -> str:
        """The end-of-file block, without keys that the file keeps in its top front matter ('' if nothing is left)."""
        lines = cls._drop_keys(end.rstrip('\\n').split('\\n'), kept_keys)
        return '\\n'.join(lines) + '\\n' if any(cls.KEY_RE.match(line) for line in lines) else ''
    
    @classmethod
    def _split_trailing_block(cls, text: str) -> Tuple[str, Optional[str]]:
        """Split off the related-information block at the end of the text.
        
        Returns (text without the block, the YAML inside the block or None).
        """
        pattern = r'\\n*\\{/\\*[ \\t]*\\n(' + re.escape(cls.RELATED_MARKER) + r'\\n.*?)\\n?\\*/\\}[ \\t]*\\n*\\Z'
        match = re.search(pattern, text, re.DOTALL)
        if not match:
            return text, None
        return text[:match.start()], match.group(1)
    
    def update_file(self, file_path: Path) -> None:
        """Replace the front matter of a .md/.mdx file, or of a notebook's first markdown cell, in place.
        
        The related-information block goes at the end of the file (the last markdown cell of a notebook).
        """
        analysis = self.analyze_file(file_path)
        top, end = self.generate_metadata_parts(file_path, analysis)
        raw = file_path.read_bytes().decode('utf-8')  # decoded as bytes so line endings are kept as they are
        
        if file_path.suffix == '.ipynb':
            new_raw = self._update_notebook_text(raw, top, end)
        else:
            nl = '\\r\\n' if '\\r\\n' in raw else '\\n'
            text = raw.replace('\\r\\n', '\\n')
            match = re.match(r'---[ \\t]*\\n(.*?)\\n---[ \\t]*(?:\\n|\\Z)', text, re.DOTALL)
            existing = match.group(1) if match else None
            body = text[match.end():] if match else '\\n' + text
            body, _ = self._split_trailing_block(body)  # drop a related block from an earlier run
            new_text = self._merge_front_matter(top, existing) + body.rstrip('\\n') + '\\n'
            related = self._related_block(end, {key for key, _ in self._extra_keys(existing)})
            if related:
                new_text += '\\n' + related
            new_raw = new_text.replace('\\n', nl)
        
        file_path.write_bytes(new_raw.encode('utf-8'))
        print(f"[OK] Updated {file_path} ({analysis['category']})")
    
    def _update_notebook_text(self, raw: str, top: str, end: str) -> str:
        """Return the notebook JSON text with the front matter replaced in the first markdown cell and the
        related block placed at the end of the last markdown cell.
        
        Only those cells' source arrays are rewritten, so the rest of the file is left untouched.
        """
        if json.loads(raw)['cells'][-1].get('cell_type') != 'markdown':
            raise ValueError('the last cell is not a markdown cell, so the related block cannot go at the end')
        kept = set()
        
        def first_cell(text: str) -> str:
            match = re.match(r'---[ \\t]*\\n(.*?)\\n---[ \\t]*(?:\\n|\\Z)', text, re.DOTALL)
            existing = match.group(1) if match else None
            kept.update(key for key, _ in self._extra_keys(existing))
            return self._merge_front_matter(top, existing) + (text[match.end():] if match else '\\n' + text)
        
        def last_cell(text: str) -> str:
            body, _ = self._split_trailing_block(text)  # drop a related block from an earlier run
            related = self._related_block(end, kept)
            return body.rstrip('\\n') + ('\\n\\n' + related.rstrip('\\n') if related else '')
        
        raw = self._rewrite_markdown_cell(raw, 'first', first_cell)
        return self._rewrite_markdown_cell(raw, 'last', last_cell)
    
    @staticmethod
    def _rewrite_markdown_cell(raw: str, position: str, transform) -> str:
        """Apply transform(text) -> text to the first or last markdown cell of the notebook text `raw`."""
        notebook = json.loads(raw)
        indexes = [i for i, c in enumerate(notebook['cells']) if c.get('cell_type') == 'markdown']
        markers = list(re.finditer(r'"cell_type"\\s*:\\s*"markdown"', raw))
        if not indexes or len(markers) != len(indexes):
            raise ValueError('could not match the notebook text to its markdown cells')
        cell_index = indexes[0] if position == 'first' else indexes[-1]
        marker = markers[0] if position == 'first' else markers[-1]
        old_source = notebook['cells'][cell_index]['source']
        if not isinstance(old_source, list):
            raise ValueError('markdown cell source is not a list of lines')
        
        # Locate that cell's source array in the raw text
        source_key = re.compile(r'"source"\\s*:\\s*\\[').search(raw, marker.end())
        start = source_key.end() - 1
        parsed, end = json.JSONDecoder().raw_decode(raw, start)
        if parsed != old_source:
            raise ValueError('could not locate the markdown cell in the notebook text')
        
        parts = transform(''.join(old_source)).split('\\n')
        new_source = [p + '\\n' for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
        
        # Re-serialize the array with the file's own indentation
        old_array = raw[start:end]
        lead = re.match(r'\\[(\\s*)"', old_array).group(1)
        trail = re.search(r'(\\s*)\\]\\Z', old_array).group(1)
        new_array = '[' + lead + (',' + lead).join(json.dumps(line, ensure_ascii=False) for line in new_source) + trail + ']'
        new_raw = raw[:start] + new_array + raw[end:]
        
        # Safety check: only that cell's source may have changed
        notebook['cells'][cell_index]['source'] = new_source
        if json.loads(new_raw) != notebook:
            raise ValueError('internal error: notebook changed outside the markdown cell being updated')
        return new_raw
    
''',
)
p.write_text(s, encoding='utf-8')
print('patched OK')
