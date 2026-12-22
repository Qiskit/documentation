from docutils import nodes
from docutils.nodes import Node
from sphinx.locale import admonitionlabels
from sphinx_markdown_builder.translator import pushing_context

from sphinx_quantum_docs_builder.mdx import open_tag
from sphinx_quantum_docs_builder.translator.core import CoreMixin

ADMONITION_TYPE_MAP = {
    "note": "note",
    "seealso": "note",
    "tip": "tip",
    "hint": "tip",
    "caution": "caution",
    "warning": "caution",
    "attention": "caution",
    "danger": "danger",
    "error": "danger",
    "important": "danger",
}


class AdmonitionMixin(CoreMixin):
    def open_admonition(self, kind: str, title: str) -> None:
        self.add_block(open_tag("Admonition", {"type": kind, "title": title}))

    def close_admonition(self) -> None:
        self.add_block("</Admonition>")

    def open_labeled_admonition(self, kind: str) -> None:
        self.open_admonition(ADMONITION_TYPE_MAP[kind], str(admonitionlabels[kind]))

    def dispatch_visit(self, node: Node) -> None:
        if type(node).__name__ in ADMONITION_TYPE_MAP:
            self.open_labeled_admonition(type(node).__name__)
        else:
            super().dispatch_visit(node)

    def dispatch_departure(self, node: Node) -> None:
        if type(node).__name__ in ADMONITION_TYPE_MAP:
            self.close_admonition()
        else:
            super().dispatch_departure(node)

    def visit_admonition(self, node: nodes.admonition) -> None:
        kind = next(
            (
                ADMONITION_TYPE_MAP[c]
                for c in node["classes"]
                if c in ADMONITION_TYPE_MAP
            ),
            "note",
        )
        title = next((c for c in node.children if isinstance(c, nodes.title)), None)
        self.open_admonition(kind, title.astext() if title else "")

    def depart_admonition(self, node: nodes.admonition) -> None:
        self.close_admonition()

    @pushing_context
    def visit_title(self, node: nodes.title) -> None:
        if isinstance(node.parent, nodes.Admonition):
            raise nodes.SkipNode
        super().visit_title(node)

    def visit_AdmonitionNode(self, node: nodes.Element) -> None:
        self.open_labeled_admonition(
            "warning" if "warning" in node["classes"] else "note"
        )

    def depart_AdmonitionNode(self, node: nodes.Element) -> None:
        self.close_admonition()
