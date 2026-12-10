import pathlib

p = pathlib.Path('METADATA/add_metadata.py')
s = p.read_text(encoding='utf-8-sig')
old = (
    '        """Escape double quotes so the value is safe inside a double-quoted YAML string."""\n'
    "        return str(value).replace('\"', '\\\\\"')\n"
)
new = (
    '        """Escape backslashes and double quotes so the value is safe inside a double-quoted YAML string."""\n'
    "        return str(value).replace('\\\\', '\\\\\\\\').replace('\"', '\\\\\"')\n"
)
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new), encoding='utf-8')
print('patched OK')
