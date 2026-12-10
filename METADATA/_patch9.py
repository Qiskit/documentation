import pathlib


def edit(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8-sig')
    for old, new in pairs:
        assert s.count(old) == 1, f'{path}: expected one match for {old[:50]!r}, found {s.count(old)}'
        s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')


edit('METADATA/add_metadata.py', [
    (
        "        Changelog pages get neither reading_time nor related_docs.\n",
        "        Changelog and release-notes pages get neither reading_time nor related_docs.\n",
    ),
    (
        "        is_changelog = 'changelog' in file_path.stem.lower()\n",
        "        is_changelog = self._is_changelog(file_path)\n",
    ),
    (
        "        elif not is_tutorial:\n            pass  # changelog pages: no reading time\n",
        "        elif not is_tutorial:\n            pass  # changelog / release-notes pages: no reading time\n",
    ),
    (
        "    @staticmethod\n"
        "    def _keys_to_omit(file_path: Path) -> set:\n"
        "        \"\"\"Keys that must not appear in this file's metadata at all.\"\"\"\n"
        "        return {'reading_time', 'related_docs'} if 'changelog' in file_path.stem.lower() else set()\n",
        "    @staticmethod\n"
        "    def _is_changelog(file_path: Path) -> bool:\n"
        "        \"\"\"Changelog and release-notes pages (judged by file name).\"\"\"\n"
        "        stem = file_path.stem.lower().replace('_', '-')\n"
        "        return 'changelog' in stem or 'release-notes' in stem\n"
        "    \n"
        "    @classmethod\n"
        "    def _keys_to_omit(cls, file_path: Path) -> set:\n"
        "        \"\"\"Keys that must not appear in this file's metadata at all.\"\"\"\n"
        "        return {'reading_time', 'related_docs'} if cls._is_changelog(file_path) else set()\n",
    ),
])

edit('METADATA/README.md', [(
    'Changelog pages (file names containing "changelog") get neither `reading_time` nor `related_docs`.',
    'Changelog and release-notes pages (file names containing "changelog" or "release-notes") get neither '
    '`reading_time` nor `related_docs`.',
)])

edit('METADATA/SCRIPT_USAGE.md', [(
    'Changelog pages (file names containing "changelog") get no `reading_time` and no `related_docs`; '
    'if a changelog already has them, `--update` removes them.',
    'Changelog and release-notes pages (file names containing "changelog" or "release-notes") get no '
    '`reading_time` and no `related_docs`; if such a page already has them, `--update` removes them.',
)])
print('patched OK')
