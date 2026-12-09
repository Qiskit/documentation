# sphinx-quantum-docs-builder

A Sphinx extension that writes a package's documentation, prose and Python API, as MDX pages for the IBM Quantum documentation site. It builds on [sphinx-markdown-builder](https://github.com/liran-funaro/sphinx-markdown-builder).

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

Then build the project with the `quantum-docs` builder:

```sh
sphinx-build -b quantum-docs <docs dir> <output dir>
```

## Output

- An `.mdx` file per document, at its Sphinx docname path.
- `manifest.json`: every page's title and toctrees, used by the site's tables of contents.
- `_images/`: the images the pages use.

## Options

The builder has no settings of its own. It reads these standard Sphinx options from `conf.py`:

| Option                                     | Effect                                                                                        |
| ------------------------------------------ | --------------------------------------------------------------------------------------------- |
| `linkcode_resolve` (`sphinx.ext.linkcode`) | Each API signature gets a "View source on GitHub" link.                                       |
| `maximum_signature_line_length`            | Signatures longer than this show one parameter per line. Without it, signatures are one line. |

## Warnings

Warnings use the type `quantum-docs` with a subtype, so they can be listed in `suppress_warnings`.

| Warning                 | Meaning                                                       |
| ----------------------- | ------------------------------------------------------------- |
| `quantum-docs.no_title` | The document has no title, so its frontmatter has no `title`. |
| `quantum-docs.unmapped` | The content has no MDX form.                                  |
| `quantum-docs.image`    | An image could not be copied to the output.                   |

## Development

From this folder:

```sh
python3.10 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/sphinx-build -b quantum-docs <source dir> <output dir>
```
