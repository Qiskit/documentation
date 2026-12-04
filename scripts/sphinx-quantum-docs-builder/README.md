# sphinx-quantum-docs-builder

A Sphinx extension that writes a package's Python API documentation as MDX pages for the IBM Quantum documentation site. It builds on [sphinx-markdown-builder](https://github.com/liran-funaro/sphinx-markdown-builder).

## Install

The package is not published to PyPI. Install it from this repository, pinned to a commit:

```sh
pip install "sphinx-quantum-docs-builder @ git+https://github.com/Qiskit/documentation.git@<commit>#subdirectory=scripts/sphinx-quantum-docs-builder"
```

In `tox.ini`, escape the `#`:

```ini
[testenv:docs]
quantum-docs-builder-commit = <commit>
deps =
  sphinx-quantum-docs-builder @ git+https://github.com/Qiskit/documentation.git@{[testenv:docs]quantum-docs-builder-commit}\#subdirectory=scripts/sphinx-quantum-docs-builder
```

## Usage

Add the extension to your `conf.py`:

```python
extensions = ["sphinx_quantum_docs_builder"]
```

Then build the API project with the `quantum-docs` builder:

```sh
sphinx-build -b quantum-docs <API project> <output dir>
```

Each document is written as an `.mdx` file with `title` and `description` frontmatter taken from the document's title.

## Project layout

The builder writes every document in the Sphinx project, so the project holds only API pages. Prose lives outside Sphinx as MDX and notebooks.

### API only

The `docs/` folder is the Sphinx project.

```text
docs/
  conf.py
  index.rst
  <module pages>.rst
  release-notes.rst
  stubs/             autosummary output, from `:toctree: stubs/`
```

### API and prose

Prose and the API project sit side by side.

```text
docs/
  guides/            prose, not built by Sphinx
  api/           the API Sphinx project (can be any folder name)
    conf.py
    index.rst
    <module pages>.rst
    release-notes.rst
    stubs/
```

### Python and C APIs

The C API is a `c/` folder inside the same project, with its own index.

```text
docs/
  guides/            prose, if any
  api/
    conf.py
    index.rst
    <module pages>.rst
    release-notes.rst
    stubs/
    c/
      index.rst
      <C pages>.rst
```

## Warnings

Warnings use the type `quantum-docs` with a subtype, so they can be listed in `suppress_warnings`.

| Warning                 | Meaning                                                                        |
| ----------------------- | ------------------------------------------------------------------------------ |
| `quantum-docs.no_title` | The document has no title, so its frontmatter has no `title` or `description`. |
| `quantum-docs.unmapped` | The content has no MDX form and is not written, for example a `raw` directive. |

## Development

From this folder:

```sh
python3.10 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/sphinx-build -b quantum-docs <source dir> <output dir>
```
