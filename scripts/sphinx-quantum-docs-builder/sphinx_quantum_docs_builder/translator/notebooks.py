from docutils import nodes
from sphinx.util import logging
from sphinx_markdown_builder.translator import MarkdownTranslator

from sphinx_quantum_docs_builder.mdx import code_fence

logger = logging.getLogger(__name__)

NOTEBOOK_OUTPUT_COMPONENT = "NotebookOutput"
NOTEBOOK_LANGUAGES = {"ipython3": "python", "ipython": "python"}


class NotebookMixin(MarkdownTranslator):
    def __init__(self, document: nodes.document, builder):
        super().__init__(document, builder)
        self.in_notebook_output = False

    def visit_container(self, node: nodes.container) -> None:
        if "nboutput" in node["classes"] and not self.in_notebook_output:
            self.in_notebook_output = True
            self.add(f"<{NOTEBOOK_OUTPUT_COMPONENT}>", prefix_eol=2, suffix_eol=2)

    def depart_container(self, node: nodes.container) -> None:
        if "nblast" in node["classes"] and self.in_notebook_output:
            self.in_notebook_output = False
            self.add(f"</{NOTEBOOK_OUTPUT_COMPONENT}>", prefix_eol=2, suffix_eol=2)

    def visit_CodeAreaNode(self, node: nodes.Element) -> None:
        block = node.next_node(nodes.literal_block)
        if block is not None and "input_area" in block["classes"]:
            language = block.get("language", "")
            fence = code_fence(block.astext(), NOTEBOOK_LANGUAGES.get(language, language))
            self.add(fence, prefix_eol=2, suffix_eol=2)
            raise nodes.SkipNode
        text = next(
            (
                raw.astext()
                for raw in node.findall(nodes.raw)
                if raw.get("format") == "text"
            ),
            None,
        )
        if text is None:
            logger.warning(
                "notebook output has no text form",
                type="quantum-docs",
                subtype="unmapped",
                location=node,
            )
        elif text.strip():
            self.add(code_fence(text), prefix_eol=2, suffix_eol=2)
        raise nodes.SkipNode

    def visit_FancyOutputNode(self, node: nodes.Element) -> None:
        pass

    def depart_FancyOutputNode(self, node: nodes.Element) -> None:
        pass
