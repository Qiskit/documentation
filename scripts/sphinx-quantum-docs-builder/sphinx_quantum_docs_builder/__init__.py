from sphinx.application import Sphinx

from sphinx_quantum_docs_builder.builder import QuantumDocsBuilder

__version__ = "0.0.1"


def setup(app: Sphinx) -> dict:
    app.setup_extension("sphinx_markdown_builder")
    app.add_builder(QuantumDocsBuilder)
    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
