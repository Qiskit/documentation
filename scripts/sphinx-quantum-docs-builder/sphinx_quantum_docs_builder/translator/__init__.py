from sphinx_quantum_docs_builder.translator.admonitions import AdmonitionMixin
from sphinx_quantum_docs_builder.translator.api import ApiMixin
from sphinx_quantum_docs_builder.translator.core import CoreMixin
from sphinx_quantum_docs_builder.translator.notebooks import NotebookMixin


class QuantumDocsTranslator(NotebookMixin, AdmonitionMixin, ApiMixin, CoreMixin):
    pass
