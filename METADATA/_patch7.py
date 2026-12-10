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
        "        Guides get core + content-feature blocks, plus reading_time.\n",
        "        Guides get core + content-feature blocks, plus reading_time.\n"
        "        Changelog pages get neither reading_time nor related_docs.\n",
    ),
    (
        "        if not is_tutorial:\n"
        "            lines += ['', '# Reading Time', f'reading_time: \"{analysis[\"reading_time\"]}\"']\n",
        "        is_changelog = 'changelog' in file_path.stem.lower()\n"
        "        if not is_tutorial and not is_changelog:\n"
        "            lines += ['', '# Reading Time', f'reading_time: \"{analysis[\"reading_time\"]}\"']\n"
        "        elif not is_tutorial:\n"
        "            pass  # changelog pages: no reading time\n",
    ),
    (
        "        end = [\n"
        "            '{/*',\n"
        "            self.RELATED_MARKER,\n"
        "            'related_docs:',\n"
        "            self._format_yaml_list(analysis.get('related_docs', []), '  - '),\n"
        "        ]\n"
        "        if analysis.get('prerequisites'):\n"
        "            end += ['prerequisites:', self._format_yaml_list(analysis['prerequisites'], '  - ')]\n"
        "        end.append('*/}')\n"
        "        return '\\n'.join(lines) + '\\n', '\\n'.join(end) + '\\n'\n",
        "        end = ['{/*', self.RELATED_MARKER]\n"
        "        if not is_changelog:\n"
        "            end += ['related_docs:', self._format_yaml_list(analysis.get('related_docs', []), '  - ')]\n"
        "        if analysis.get('prerequisites'):\n"
        "            end += ['prerequisites:', self._format_yaml_list(analysis['prerequisites'], '  - ')]\n"
        "        end.append('*/}')\n"
        "        # No end block at all when nothing is left to put in it (for example a changelog without prerequisites)\n"
        "        has_content = any(self.KEY_RE.match(line) for line in end)\n"
        "        return '\\n'.join(lines) + '\\n', ('\\n'.join(end) + '\\n' if has_content else '')\n",
    ),
    (
        "        return top + '\\n' + end\n",
        "        return top + ('\\n' + end if end else '')\n",
    ),
])

edit('METADATA/README.md', [(
    '- **reading_time**: Estimated reading time (for example "8 min"), calculated from the word count. '
    'Include it for guides; tutorials use `completion_time` instead.',
    '- **reading_time**: Estimated reading time (for example "8 min"), calculated from the word count. '
    'Include it for guides; tutorials use `completion_time` instead. Changelog pages (file names containing '
    '"changelog") get neither `reading_time` nor `related_docs`.',
)])
print('patched OK')
