from docutils import nodes
from sphinx import addnodes
from sphinx.util import logging
from sphinx_markdown_builder.contexts import (
    SubContext,
    SubContextParams,
    TitleContext,
    WrappedContext,
)
from sphinx_markdown_builder.translator import MarkdownTranslator, pushing_context

from sphinx_quantum_docs_builder.mdx import escape_mdx_chars, image_uri
from sphinx_quantum_docs_builder.pages import DESCRIPTION_META

logger = logging.getLogger(__name__)

HEADING_LEVELS = range(1, 7)


class CoreMixin(MarkdownTranslator):
    def visit_Text(self, node: nodes.Text) -> None:
        text = node.astext().replace("\r", "")
        if (
            self.config.markdown_flavor == "github"
            and not self.status.preserve_line_breaks
        ):
            text = text.replace("\n", " ")
        if self.status.escape_text:
            text = escape_mdx_chars(text)
        self.add(text)

    def visit_comment(self, node: nodes.comment) -> None:
        raise nodes.SkipNode

    def visit_raw(self, node: nodes.raw) -> None:
        logger.warning(
            "raw %s content is not written",
            node.get("format", ""),
            type="quantum-docs",
            subtype="unmapped",
            location=node,
        )
        raise nodes.SkipNode

    def visit_meta(self, node: nodes.meta) -> None:
        if node.get("name") != DESCRIPTION_META:
            logger.warning(
                "meta %s is not written",
                node.get("name") or node.get("http-equiv") or "",
                type="quantum-docs",
                subtype="unmapped",
                location=node,
            )
        raise nodes.SkipNode

    def visit_image(self, node: nodes.image) -> None:
        alt = node.get("alt", "image")
        uri = node["uri"]
        name = self.builder.images.get(uri)
        self.add(f"![{alt}]({image_uri(name)})" if name else f"![{alt}]({uri})")

    @pushing_context
    def visit_rubric(self, node: nodes.rubric) -> None:
        level = node.get("heading-level")
        if level in HEADING_LEVELS:
            self._push_context(TitleContext(level))
        else:
            self._push_context(SubContext(SubContextParams(2, 2)))

    def visit_versionmodified(self, node: addnodes.versionmodified) -> None:
        pass

    def depart_versionmodified(self, node: addnodes.versionmodified) -> None:
        pass

    def visit_term(self, node: nodes.term) -> None:
        self.ensure_eol(2)
        for anchor in node.get("ids", []):
            self._add_anchor(anchor)
        self._push_context(WrappedContext("**", params=SubContextParams(2, 2)))

    def depart_term(self, node: nodes.term) -> None:
        self._pop_context()

    def visit_definition(self, node: nodes.definition) -> None:
        self._push_context(SubContext(SubContextParams(2, 2)))

    def depart_definition(self, node: nodes.definition) -> None:
        self._pop_context()
