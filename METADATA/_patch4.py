import pathlib

p = pathlib.Path('METADATA/add_metadata.py')
s = p.read_text(encoding='utf-8-sig')

start = s.index("    @classmethod\n    def _merge_front_matter")
end = s.index("    @classmethod\n    def _related_block")
new = '''    @classmethod
    def _merge_front_matter(cls, generated: str, existing: Optional[str]) -> str:
        """Combine generated front matter with the existing front matter body.
        
        title and description come from the generated text (which already reuses the existing ones).
        Every other existing key is kept: if the script also generates that key, the existing value
        replaces the generated one in the same position; other existing keys go at the end.
        """
        extras = dict(cls._extra_keys(existing))
        if not extras:
            return generated
        
        # Split the generated text into segments: a key with its continuation lines, or a comment/blank line
        segments: List[Tuple[Optional[str], List[str]]] = []
        for line in generated.rstrip('\\n').split('\\n')[1:-1]:  # without the opening and closing ---
            match = cls.KEY_RE.match(line)
            if match:
                segments.append((match.group(1), [line]))
            elif segments and segments[-1][0] is not None and line.startswith((' ', '\\t')):
                segments[-1][1].append(line)
            else:
                segments.append((None, [line]))
        
        lines = ['---']
        generated_keys = set()
        for key, seg_lines in segments:
            if key is not None:
                generated_keys.add(key)
            lines.extend(extras[key] if key in extras else seg_lines)
        remaining = [(key, extra) for key, extra in extras.items() if key not in generated_keys]
        if remaining:
            lines.append('')
            for _, extra in remaining:
                lines.extend(extra)
        lines.append('---')
        return '\\n'.join(lines) + '\\n'
    
'''
s = s[:start] + new + s[end:]
p.write_text(s, encoding='utf-8')
print('patched OK')
