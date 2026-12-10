import pathlib

p = pathlib.Path('METADATA/add_metadata.py')
s = p.read_text(encoding='utf-8-sig')


def once(old, new):
    global s
    assert s.count(old) == 1, f'expected one match for {old[:60]!r}, found {s.count(old)}'
    s = s.replace(old, new)


# 1. Comments (and anything else at column 0 that is not a list item) end a key's block
once(
    "        blocks: List[List] = []  # [key, [lines]]\n"
    "        for line in (existing or '').split('\\n'):\n"
    "            line = line.rstrip('\\r')\n"
    "            match = cls.KEY_RE.match(line)\n"
    "            if match:\n"
    "                blocks.append([match.group(1), [line]])\n"
    "            elif blocks:\n"
    "                blocks[-1][1].append(line)\n",
    "        blocks: List[List] = []  # [key, [lines]]\n"
    "        current = None\n"
    "        for line in (existing or '').split('\\n'):\n"
    "            line = line.rstrip('\\r')\n"
    "            match = cls.KEY_RE.match(line)\n"
    "            if match:\n"
    "                current = [match.group(1), [line]]\n"
    "                blocks.append(current)\n"
    "            elif current and (not line.strip() or line.startswith((' ', '\\t', '- '))):\n"
    "                current[1].append(line)  # continuation of the key's value\n"
    "            else:\n"
    "                current = None  # a comment line ends the key's block\n",
)

# 2. Deterministic keyword order (was an unordered set, so the 10-keyword cut changed from run to run)
once(
    "        return list(keywords)[:10]  # Limit to 10 keywords",
    "        return sorted(keywords)[:10]  # Limit to 10 keywords (sorted so the result is the same on every run)",
)
p.write_text(s, encoding='utf-8')
print('patched OK')
