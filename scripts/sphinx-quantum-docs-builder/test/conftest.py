import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import pytest
from sphinx_build import Build, BuildProject

EXTENSIONS = ["sphinx_quantum_docs_builder"]


@pytest.fixture
def build(tmp_path: Path) -> BuildProject:
    """Build a Sphinx project written from `files` with the quantum-docs builder.

    `files` maps paths in the source folder to their content. Each build runs in its
    own process, so Sphinx's global state never leaks between tests. Each call uses
    fresh folders, so a test can build more than once.
    """
    builds = 0

    def run(
        files: dict[str, str],
        conf: str = "",
        extensions: list[str] | None = None,
    ) -> Build:
        nonlocal builds
        builds += 1
        root = tmp_path / f"build{builds}"
        src = root / "src"
        out = root / "out"
        warnings_file = root / "warnings.txt"
        header = dedent(
            f"""\
            import os
            import sys

            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            extensions = {EXTENSIONS + (extensions or [])!r}
            """
        )
        for name, content in {"conf.py": header + dedent(conf), **files}.items():
            path = src / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(dedent(content), encoding="utf-8")
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "sphinx",
                "build",
                "-b",
                "quantum-docs",
                "-q",
                "-d",
                str(root / "doctrees"),
                "-w",
                str(warnings_file),
                str(src),
                str(out),
            ],
            capture_output=True,
            check=False,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        warnings = (
            warnings_file.read_text(encoding="utf-8") if warnings_file.exists() else ""
        )
        return Build(out, warnings)

    return run
