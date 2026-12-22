from functools import cached_property

from docutils import nodes
from sphinx import addnodes
from sphinx.util import logging
from sphinx.util.docfields import Field
from sphinx_markdown_builder.contexts import (
    IndentContext,
    PushContext,
    SubContextParams,
    TableContext,
    TitleContext,
    WrappedContext,
)
from sphinx_markdown_builder.translator import MarkdownTranslator, pushing_context

from sphinx_quantum_docs_builder.mdx import (
    code_language,
    escape_alt,
    escape_mdx_chars,
    fence_for,
    image_uri,
    link_uri,
    open_tag,
)
from sphinx_quantum_docs_builder.pages import DESCRIPTION_META
from sphinx_quantum_docs_builder.translator.fields import (
    field_items,
    label_fields,
)

logger = logging.getLogger(__name__)

HEADING_LEVELS = range(1, 7)

# sphinx-markdown-builder's `*…*` adds a space before `*` when the text starts with
# a non-letter (e.g. a link), causing stray spaces. `<em>` needs no such rule.
ITALIC = PushContext(WrappedContext, "<em>", "</em>")


class HeaderlessTableContext(TableContext):
    def make(self):
        if not self.headers and self.body:
            self.headers = [[[] for _ in self.body[0]]]
        return super().make()


class CoreMixin(MarkdownTranslator):
    @pushing_context
    def visit_table(self, node: nodes.table) -> None:
        self._push_context(HeaderlessTableContext(params=SubContextParams(2, 1)))

    @pushing_context
    def visit_emphasis(self, node: nodes.emphasis) -> None:
        self._push_context(ITALIC.create(node, "emphasis"))

    @pushing_context
    def visit_literal_emphasis(self, node: addnodes.literal_emphasis) -> None:
        self._push_context(ITALIC.create(node, "literal_emphasis"))

    @pushing_context
    def visit_desc_annotation(self, node: addnodes.desc_annotation) -> None:
        self._push_context(ITALIC.create(node, "desc_annotation"))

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

    def add_block(self, value: str) -> None:
        self.add(value, prefix_eol=2, suffix_eol=2)

    def start_code_block(self, node: nodes.Element, language: str) -> None:
        node["fence"] = fence_for(node.astext())
        self._push_status(escape_text=False, preserve_line_breaks=True)
        self.add(node["fence"] + code_language(language), prefix_eol=1, suffix_eol=1)

    def end_code_block(self, node: nodes.Element) -> None:
        self.add(node["fence"], prefix_eol=1, suffix_eol=2)
        self._pop_status()

    def visit_literal_block(self, node: nodes.literal_block) -> None:
        classes = node.get("classes", [])
        fallback = classes[1] if "code" in classes and len(classes) > 1 else ""
        self.start_code_block(node, node.get("language") or fallback)

    def depart_literal_block(self, node: nodes.literal_block) -> None:
        self.end_code_block(node)

    def visit_doctest_block(self, node: nodes.doctest_block) -> None:
        self.start_code_block(node, "pycon")

    def depart_doctest_block(self, node: nodes.doctest_block) -> None:
        self.end_code_block(node)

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
        alt = escape_alt(node.get("alt", "image"))
        uri = node["uri"]
        name = self.builder.images.get(uri)
        self.add(f"![{alt}]({link_uri(image_uri(name) if name else uri)})")

    @pushing_context
    def visit_rubric(self, node: nodes.rubric) -> None:
        level = node.get("heading-level")
        if level in HEADING_LEVELS:
            self._push_context(TitleContext(level))
        else:
            self._push_context(
                WrappedContext(
                    "<ApiSectionLabel>",
                    "</ApiSectionLabel>",
                    params=SubContextParams(2, 2),
                )
            )

    @pushing_context
    def visit_abbreviation(self, node: nodes.abbreviation) -> None:
        explanation = node.get("explanation")
        if explanation:
            tag = open_tag("DefinitionTooltip", {"definition": explanation})
            self._push_context(WrappedContext(tag, "</DefinitionTooltip>"))
        else:
            self._push_context(WrappedContext("<abbr>", "</abbr>"))

    def visit_versionmodified(self, node: addnodes.versionmodified) -> None:
        pass

    def depart_versionmodified(self, node: addnodes.versionmodified) -> None:
        pass

    # sphinx-markdown-builder leaves blank lines inside a block quote without `>`,
    # which ends the quote early and breaks JSX that spans the blank line.
    @pushing_context
    def visit_block_quote(self, node: nodes.block_quote) -> None:
        self._push_context(IndentContext("> ", empty=True))

    # definition lists as <dl>/<dt>/<dd>, MDX has no definition-list syntax, and the stock form doesn't render.
    def visit_definition_list(self, node: nodes.definition_list) -> None:
        self.add_block("<dl>")

    def depart_definition_list(self, node: nodes.definition_list) -> None:
        self.add_block("</dl>")

    @pushing_context
    def visit_term(self, node: nodes.term) -> None:
        ids = node.get("ids") or []
        for anchor in ids[1:]:
            self._add_anchor(anchor)
        tag = open_tag("dt", {"id": ids[0] if ids else None})
        self._push_context(WrappedContext(tag, "</dt>", params=SubContextParams(2, 2)))

    def visit_definition(self, node: nodes.definition) -> None:
        self.add_block("<dd>")

    def depart_definition(self, node: nodes.definition) -> None:
        self.add_block("</dd>")

    def visit_field_list(self, node: nodes.field_list) -> None:
        self.add_block("<ApiFields>")

    def depart_field_list(self, node: nodes.field_list) -> None:
        self.add_block("</ApiFields>")

    def visit_field(self, node: nodes.field) -> None:
        pass

    def depart_field(self, node: nodes.field) -> None:
        pass

    @pushing_context
    def visit_field_name(self, node: nodes.field_name) -> None:
        self._push_context(
            WrappedContext("<dt>", "</dt>", params=SubContextParams(2, 2))
        )

    @cached_property
    def label_fields(self) -> dict[str, Field]:
        return label_fields(self.builder.env)

    def visit_field_body(self, node: nodes.field_body) -> None:
        self.add_block("<dd>")
        items = field_items(node, self.label_fields)
        if items is not None:
            node.children = []
            node += items
            node["field_items"] = True
            self.add_block("<ApiFieldItems>")

    def depart_field_body(self, node: nodes.field_body) -> None:
        if node.get("field_items"):
            self.add_block("</ApiFieldItems>")
        self.add_block("</dd>")
