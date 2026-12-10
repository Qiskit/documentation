import pathlib


def edit(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8-sig')
    for old, new in pairs:
        assert s.count(old) == 1, f'{path}: expected one match for {old[:50]!r}, found {s.count(old)}'
        s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')


edit('METADATA/add_metadata.py', [
    # 1. analysis: extract next steps from the file
    (
        "            'learning_outcomes': self._extract_learning_outcomes(text_content),\n",
        "            'learning_outcomes': self._extract_learning_outcomes(text_content),\n"
        "            'next_steps': self._extract_next_steps(text_content),\n",
    ),
    (
        "    def _extract_prerequisites(self, text: str) -> List[str]:",
        "    def _extract_next_steps(self, text: str) -> List[str]:\n"
        "        \"\"\"Extract the items under a 'Next steps' heading (list items, also inside an Admonition).\"\"\"\n"
        "        return self._extract_section_items(text, r'Next steps')\n"
        "    \n"
        "    def _extract_prerequisites(self, text: str) -> List[str]:",
    ),
    # 2. generation: only when the section exists in the file
    (
        "                f'summary: \"{self._q(analysis[\"summary\"])}\"',\n"
        "                'learning_outcomes:',\n"
        "                self._format_yaml_list(analysis.get('learning_outcomes', []), '  - '),\n"
        "                'next_steps:',\n"
        "                '  - \"TODO\"',\n"
        "            ]\n",
        "                f'summary: \"{self._q(analysis[\"summary\"])}\"',\n"
        "            ]\n"
        "            # Only when the file has a \"Learning outcomes\" / \"Next steps\" section\n"
        "            if analysis.get('learning_outcomes'):\n"
        "                lines += ['learning_outcomes:', self._format_yaml_list(analysis['learning_outcomes'], '  - ')]\n"
        "            if analysis.get('next_steps'):\n"
        "                lines += ['next_steps:', self._format_yaml_list(analysis['next_steps'], '  - ')]\n",
    ),
    (
        "        Tutorials get the tutorial blocks instead (completion_time, summary,\n"
        "        learning_outcomes, next_steps, and qpu_usage_estimate when hardware is required).\n",
        "        Tutorials get the tutorial blocks instead (completion_time, summary, qpu_usage_estimate when\n"
        "        hardware is required, and learning_outcomes / next_steps only if the file has those sections).\n",
    ),
    # 3. earlier runs wrote "TODO" placeholders: drop them so they are not kept as "existing" values
    (
        "    @classmethod\n"
        "    def _strip_keys(cls, existing: Optional[str], drop) -> Optional[str]:\n"
        "        \"\"\"Remove the keys in `drop` from an existing front matter body (used so that, for example, a\n"
        "        changelog page does not keep a reading_time written by an earlier run).\"\"\"\n"
        "        if not existing or not drop:\n"
        "            return existing\n"
        "        return '\\n'.join(cls._drop_keys(existing.split('\\n'), set(drop)))\n",
        "    @staticmethod\n"
        "    def _only_todo(lines: List[str]) -> bool:\n"
        "        \"\"\"True if a key's value is empty or only 'TODO' placeholders.\"\"\"\n"
        "        values = [lines[0].split(':', 1)[1]] + lines[1:]\n"
        "        values = [re.sub(r'^\\s*-\\s*', '', v).strip().strip('\"\\'') for v in values]\n"
        "        return all(v == '' or v.upper() == 'TODO' for v in values)\n"
        "    \n"
        "    @classmethod\n"
        "    def _strip_keys(cls, existing: Optional[str], drop) -> Optional[str]:\n"
        "        \"\"\"Remove the keys in `drop` from an existing front matter body (used so that, for example, a\n"
        "        changelog page does not keep a reading_time written by an earlier run). Also removes\n"
        "        learning_outcomes / next_steps keys that only hold TODO placeholders.\"\"\"\n"
        "        if not existing:\n"
        "            return existing\n"
        "        placeholders = {key for key, lines in cls._extra_keys(existing)\n"
        "                        if key in ('learning_outcomes', 'next_steps') and cls._only_todo(lines)}\n"
        "        drop = set(drop) | placeholders\n"
        "        if not drop:\n"
        "            return existing\n"
        "        return '\\n'.join(cls._drop_keys(existing.split('\\n'), drop))\n",
    ),
])

edit('METADATA/README.md', [
    (
        '- **learning_outcomes**: Specific, measurable outcomes. The script copies the list under the tutorial\'s '
        '"Learning outcomes" heading; if there is none, it writes `TODO`.',
        '- **learning_outcomes**: Specific, measurable outcomes. Include only if the tutorial has a "Learning outcomes" '
        'section; the script copies the list under that heading.',
    ),
    (
        '- **next_steps**: Recommended follow-up docs',
        '- **next_steps**: Recommended follow-up items. Include only if the tutorial has a "Next steps" section; the '
        'script copies the list under that heading.',
    ),
])

edit('METADATA/SCRIPT_USAGE.md', [
    (
        'learning_outcomes:\n  - "..."               # copied from the "Learning outcomes" section; TODO if there is none\n'
        'next_steps:\n  - "TODO"\n',
        'learning_outcomes:      # only if the tutorial has a "Learning outcomes" section\n  - "..."\n'
        'next_steps:             # only if the tutorial has a "Next steps" section\n  - "..."\n',
    ),
    (
        '(tutorials: `learning_outcomes` if the tutorial has no "Learning outcomes" section, `next_steps`, and '
        '`qpu_usage_estimate` if it is not detected)',
        '(tutorials: `qpu_usage_estimate` if it is not detected)',
    ),
])

edit('METADATA/metadata-template-notebook.ipynb', [
    ('"learning_outcomes:\\n",', '"learning_outcomes:   # only if the tutorial has a Learning outcomes section\\n",'),
    ('"next_steps:\\n",', '"next_steps:   # only if the tutorial has a Next steps section\\n",'),
])
print('patched OK')
