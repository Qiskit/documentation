import re

from docutils import nodes
from sphinx import addnodes
from sphinx.domains import python
from sphinx.util import logging
from sphinx_markdown_builder.contexts import (
    NoLineBreakContext,
    SubContext,
    SubContextParams,
    WrappedContext,
)
from sphinx_markdown_builder.escape import escape_markdown_chars
from sphinx_markdown_builder.translator import MarkdownTranslator

logger = logging.getLogger(__name__)

MAX_HEADING_LEVEL = 6
COMPONENTS = (
    (python.PyClasslike, "Class"),
    (python.PyFunction, "Function"),
    (python.PyMethod, "Function"),
    (python.PyProperty, "Attribute"),
    (python.PyAttribute, "Attribute"),
    (python.PyVariable, "Attribute"),
)


def escape_mdx_chars(text: str) -> str:
    return re.compile(r"([<{])").sub(r"\\\1", escape_markdown_chars(text))


def jsx_props(props: dict[str, str | bool | None]) -> str:
    parts = []
    for key, value in props.items():
        if value is True:
            parts.append(f"{key}={{true}}")
        elif isinstance(value, str) and value:
            escaped = value.replace("&", "&amp;").replace('"', "&quot;")
            parts.append(f'{key}="{escaped}"')
    return " ".join(parts)


class SignatureContext(NoLineBreakContext):
    def __init__(self):
        super().__init__(" ", SubContextParams(2, 2))

    def make(self):
        return f"<Signature>{super().make()}</Signature>"


class QuantumDocsTranslator(MarkdownTranslator):
    def __init__(self, document, builder):
        super().__init__(document, builder)
        self.components: list[str | None] = []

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

    def component_for(self, node: addnodes.desc) -> str | None:
        if node.get("domain") != "py":
            return None
        directive = self.builder.env.get_domain("py").directives.get(
            node.get("objtype", "")
        )
        if directive is None:
            return None
        return next(
            (name for base, name in COMPONENTS if issubclass(directive, base)), None
        )

    def visit_desc(self, node: addnodes.desc) -> None:
        self._push_status(desc_type=node.get("desctype", ""))
        component = self.component_for(node)
        self.components.append(component)
        if component is None:
            logger.warning(
                "no component for %s:%s",
                node.get("domain"),
                node.get("objtype"),
                type="quantum-docs",
                subtype="unmapped",
                location=node,
            )
            return
        signature = next(node.findall(addnodes.desc_signature))
        module = signature.get("module") or ""
        fullname = signature.get("fullname") or ""
        qualified = f"{module}.{fullname}" if module else fullname
        dedicated = (self.builder.current_doc_name or "").split("/")[-1] == qualified
        if not dedicated:
            depth = sum(1 for c in self.components[:-1] if c)
            level = min(MAX_HEADING_LEVEL, self.status.section_level + 1 + depth)
            name = signature.next_node(addnodes.desc_name)
            title = escape_mdx_chars(name.astext() if name else fullname)
            self.add(f"{'#' * level} {title}", prefix_eol=2, suffix_eol=2)
        ids = signature.get("ids") or []
        props = {
            "id": ids[0] if ids else None,
            "github": self.github_url(module, fullname),
            "isDedicatedPage": dedicated,
        }
        self.add(f"<{component} {jsx_props(props)}>", prefix_eol=2, suffix_eol=2)

    def depart_desc(self, node: addnodes.desc) -> None:
        component = self.components.pop()
        if component is not None:
            self.add(f"</{component}>", prefix_eol=2, suffix_eol=2)
        self._pop_status()

    def visit_desc_signature(self, node: addnodes.desc_signature) -> None:
        if self.components and self.components[-1]:
            self._push_context(SignatureContext())
        else:
            super().visit_desc_signature(node)

    def depart_desc_signature(self, node: addnodes.desc_signature) -> None:
        self._pop_context()

    def github_url(self, module: str, fullname: str) -> str | None:
        resolve = getattr(self.config, "linkcode_resolve", None)
        if not callable(resolve):
            return None
        url = resolve("py", {"module": module, "fullname": fullname})
        return url if isinstance(url, str) else None
