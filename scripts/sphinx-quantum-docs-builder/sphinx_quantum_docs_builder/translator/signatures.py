from docutils import nodes
from sphinx import addnodes
from sphinx_markdown_builder.contexts import (
    SubContext,
    SubContextParams,
    WrappedContext,
)

from sphinx_quantum_docs_builder.mdx import open_tag
from sphinx_quantum_docs_builder.translator.core import CoreMixin

SIGNATURE_NODES = (
    nodes.inline,
    addnodes.desc_name,
    addnodes.desc_addname,
    addnodes.desc_parameterlist,
    addnodes.desc_parameter,
    addnodes.desc_optional,
    addnodes.desc_annotation,
    addnodes.desc_returns,
)
WRITER_CLASSES = {
    addnodes.desc_parameter: "sig-param",
    addnodes.desc_annotation: "property",
}
RETURNS_OPEN = (
    ' <span className="sig-return"><span className="sig-return-icon">→</span>'
    ' <span className="sig-return-typehint">'
)


def span_open(classes: str) -> str:
    return open_tag("span", {"className": classes})


def span(classes: str, text: str) -> str:
    return f"{span_open(classes)}{text}</span>"


class ParameterList(SubContext):
    def __init__(self, opening: str, closing: str, separator: str = ", "):
        super().__init__()
        self.opening = opening
        self.closing = closing
        self.separator = separator
        self.count = 0

    def add(self, value: str, prefix_eol: int = 0, suffix_eol: int = 0) -> None:
        self.count += 1
        super().add(value, prefix_eol, suffix_eol)

    def make(self) -> str:
        return f"{self.opening}{super().make()}{self.closing}"


class SignatureMixin(CoreMixin):
    def __init__(self, document: nodes.document, builder):
        super().__init__(document, builder)
        self.in_signature = False

    def visit_desc_signature(self, node: addnodes.desc_signature) -> None:
        if self.current is None:
            super().visit_desc_signature(node)
            return
        self.in_signature = True
        self.add_member_prefix(node)
        first = node.parent.next_node(addnodes.desc_signature) is node
        module = node.get("module") or ""
        fullname = node.get("fullname") or ""
        source = self.source_url(module, fullname) if first else None
        tag = open_tag("ApiSignature", {"source": source})
        self._push_context(
            WrappedContext(tag, "</ApiSignature>", params=SubContextParams(2, 2))
        )

    def depart_desc_signature(self, node: addnodes.desc_signature) -> None:
        self.in_signature = False
        self._pop_context()

    def dispatch_visit(self, node: nodes.Node) -> None:
        if not (self.in_signature and isinstance(node, SIGNATURE_NODES)):
            super().dispatch_visit(node)
            return
        self._push_context(self.signature_context(node))

    def dispatch_departure(self, node: nodes.Node) -> None:
        if not (self.in_signature and isinstance(node, SIGNATURE_NODES)):
            super().dispatch_departure(node)
            return
        self._pop_context()

    def signature_context(self, node: nodes.Element) -> SubContext:
        parent = self.ctx if isinstance(self.ctx, ParameterList) else None
        separator = parent.separator if parent and parent.count else ""
        if isinstance(node, addnodes.desc_parameterlist):
            if self.is_multiline(node):
                return ParameterList(
                    span("sig-paren", "(") + span_open("sig-params"),
                    "</span>" + span("sig-paren", ")"),
                    ",<br />",
                )
            return ParameterList(span("sig-paren", "("), span("sig-paren", ")"))
        if isinstance(node, addnodes.desc_optional):
            return ParameterList(
                span("optional", "[") + separator,
                span("optional", "]"),
                parent.separator if parent else ", ",
            )
        if isinstance(node, addnodes.desc_returns):
            return WrappedContext(RETURNS_OPEN, "</span></span>")
        classes = WRITER_CLASSES.get(type(node)) or " ".join(node.get("classes", []))
        if not classes:
            return WrappedContext(separator, "")
        return WrappedContext(separator + span_open(classes), "</span>")

    def is_multiline(self, node: addnodes.desc_parameterlist) -> bool:
        max_len = (
            self.config.python_maximum_signature_line_length
            or self.config.maximum_signature_line_length
            or 0
        )
        if max_len <= 0:
            return False
        signature = node.parent
        parameters = ", ".join(child.astext() for child in node.children)
        others = "".join(
            child.astext() for child in signature.children if child is not node
        )
        return len(others) + len(parameters) + 2 > max_len

    def add_member_prefix(self, node: addnodes.desc_signature) -> None:
        classname = node.get("class")
        name = node.next_node(addnodes.desc_name)
        if not classname or name is None:
            return
        if any(n.astext() != "@" for n in node.findall(addnodes.desc_addname)):
            return
        prefix = f"{classname}."
        name.parent.insert(
            name.parent.index(name), addnodes.desc_addname(prefix, prefix)
        )

    def source_url(self, module: str, fullname: str) -> str | None:
        resolve = getattr(self.config, "linkcode_resolve", None)
        if not callable(resolve):
            return None
        url = resolve("py", {"module": module, "fullname": fullname})
        return url if isinstance(url, str) else None
