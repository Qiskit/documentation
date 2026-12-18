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

To also place type-hint parameter lists before a class's members, add the optional `typehints_order` extension. Use it with `autodoc_typehints = "description"` when your class template puts a rubric, such as `Attributes`, before the members:

```python
extensions = [
    "sphinx_quantum_docs_builder",
    "sphinx_quantum_docs_builder.typehints_order",
]
```

It changes the content for every builder, HTML included.

Then build the project with the `quantum-docs` builder:

```sh
sphinx-build -b quantum-docs <docs dir> <output dir>
```

### Expected settings

Set these in `conf.py` so API pages match the rest of the site:

```python
# Show the full module path in signatures, such as `qiskit_addon_obp.utils.simplify.simplify(...)`.
# This is the Sphinx default, so remove `add_module_names = False` if you set it.
add_module_names = True

# Put each parameter on its own line when a signature is longer than 72 characters.
maximum_signature_line_length = 72
```

Optionally, add `sphinx.ext.linkcode` and a `linkcode_resolve` function to show a source link on each signature.

### Supported extensions

- `sphinx.ext.autodoc`, `sphinx.ext.autosummary` and `sphinx.ext.napoleon`
- `sphinx.ext.intersphinx` and `sphinx.ext.linkcode`
- `sphinx.ext.doctest` and `pytest_doctestplus`
- `sphinx.ext.mathjax` and `sphinxcontrib.katex`
- `matplotlib.sphinxext.plot_directive`
- `nbsphinx`
- `reno`
- `sphinxcontrib.autodoc_pydantic`

Extensions that only change the HTML site, such as themes, copy buttons, redirects and source viewers, have no effect on the output.

## Output

- An `.mdx` file per document, at its Sphinx docname path.
- `manifest.json`: every page's title and toctrees, used by the site's tables of contents.
- `_images/`: the images the pages use.

For the page layout, links, and Markdown output, see [OUTPUT.md](OUTPUT.md).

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
