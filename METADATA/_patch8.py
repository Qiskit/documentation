import pathlib


def edit(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8-sig')
    for old, new in pairs:
        assert s.count(old) == 1, f'{path}: expected one match for {old[:50]!r}, found {s.count(old)}'
        s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')


edit('METADATA/add_metadata.py', [
    # helper that removes keys from an existing front matter body
    (
        "    @classmethod\n    def _extra_keys(cls, existing: Optional[str])",
        "    @classmethod\n"
        "    def _strip_keys(cls, existing: Optional[str], drop) -> Optional[str]:\n"
        "        \"\"\"Remove the keys in `drop` from an existing front matter body (used so that, for example, a\n"
        "        changelog page does not keep a reading_time written by an earlier run).\"\"\"\n"
        "        if not existing or not drop:\n"
        "            return existing\n"
        "        return '\\n'.join(cls._drop_keys(existing.split('\\n'), set(drop)))\n"
        "    \n"
        "    @staticmethod\n"
        "    def _keys_to_omit(file_path: Path) -> set:\n"
        "        \"\"\"Keys that must not appear in this file's metadata at all.\"\"\"\n"
        "        return {'reading_time', 'related_docs'} if 'changelog' in file_path.stem.lower() else set()\n"
        "    \n"
        "    @classmethod\n    def _extra_keys(cls, existing: Optional[str])",
    ),
    # update_file: mdx branch and notebook call
    (
        "            existing = match.group(1) if match else None\n"
        "            body = text[match.end():] if match else '\\n' + text\n",
        "            existing = self._strip_keys(match.group(1) if match else None, self._keys_to_omit(file_path))\n"
        "            body = text[match.end():] if match else '\\n' + text\n",
    ),
    (
        "            new_raw = self._update_notebook_text(raw, top, end)\n",
        "            new_raw = self._update_notebook_text(raw, top, end, self._keys_to_omit(file_path))\n",
    ),
    (
        "    def _update_notebook_text(self, raw: str, top: str, end: str) -> str:\n",
        "    def _update_notebook_text(self, raw: str, top: str, end: str, omit=frozenset()) -> str:\n",
    ),
    (
        "            existing = match.group(1) if match else None\n"
        "            kept.update(key for key, _ in self._extra_keys(existing))\n",
        "            existing = self._strip_keys(match.group(1) if match else None, omit)\n"
        "            kept.update(key for key, _ in self._extra_keys(existing))\n",
    ),
])

edit('METADATA/SCRIPT_USAGE.md', [(
    '7. **Reading time**: from word count, used as `reading_time` for guides and `completion_time` for tutorials',
    '7. **Reading time**: from word count, used as `reading_time` for guides and `completion_time` for tutorials. '
    'Changelog pages (file names containing "changelog") get no `reading_time` and no `related_docs`; '
    'if a changelog already has them, `--update` removes them.',
)])
print('patched OK')
