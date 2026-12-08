from docutils import nodes
from sphinx import addnodes
from sphinx_markdown_builder.contexts import (
    NoLineBreakContext,
    SubContext,
    SubContextParams,
    WrappedContext,
)

from sphinx_quantum_docs_builder.mdx import open_tag
from sphinx_quantum_docs_builder.translator.objects import ApiObjectsMixin

SIGNATURE_CLASSES = (
    (addnodes.desc_name, "sig-name"),
    (addnodes.desc_addname, "sig-prename"),
    (addnodes.desc_parameter, "sig-param"),
    (addnodes.desc_annotation, "property"),
)
CLASS_ALIASES = {"default_value": "default-value"}
BRACKETS = (
    (addnodes.desc_parameterlist, "(", ")"),
    (addnodes.desc_type_parameter_list, "[", "]"),
)
MAX_SIGNATURE_LENGTH = 72
SIGNATURE_PASSTHROUGH = (
    nodes.Text,
    nodes.reference,
    addnodes.pending_xref,
    addnodes.desc_signature,
    addnodes.only,
)


class SignatureContext(NoLineBreakContext):
    def __init__(self, props: dict[str, str | bool | None]):
        super().__init__(" ", SubContextParams(2, 2))
        self.props = props

    def make(self):
        return f"{open_tag('ApiSignature', self.props)}{super().make()}</ApiSignature>"


class ParameterListContext(SubContext):
    def __init__(self, opening: str, closing: str, separator: str):
        super().__init__()
        self.opening = opening
        self.closing = closing
        self.separator = separator
        self.items: list[str] = []

    def add(self, value: str, prefix_eol: int = 0, suffix_eol: int = 0) -> None:
        self.items.append(value)

    def make(self) -> str:
        return f"{self.opening}{self.separator.join(self.items)}{self.closing}"


def signature_defaults(signature: addnodes.desc_signature) -> dict[str, str]:
    defaults = {}
    for param in signature.findall(addnodes.desc_parameter):
        default = next(
            (
                child
                for child in param.findall(nodes.inline)
                if "default_value" in child["classes"]
            ),
            None,
        )
        if default is not None:
            name = next(param.findall(addnodes.desc_sig_name), None)
            if name is not None:
                defaults[name.astext()] = default.astext()
            continue
        text = param.astext()
        if "=" in text and ":" not in text:
            name, value = text.split("=", 1)
            defaults[name.strip()] = value.strip()
    return defaults


def signature_length(signature: nodes.Element) -> int:
    return sum(
        len(child.astext())
        for child in signature.children
        if not isinstance(child, addnodes.only)
        and not (
            isinstance(child, addnodes.desc_annotation)
            and child.astext().strip() in ("", "class")
        )
    )


def is_multiline(node: nodes.Element) -> bool:
    return bool(node.get("multi_line_parameter_list")) or (
        signature_length(node.parent) > MAX_SIGNATURE_LENGTH
    )


def span_open(classes: str) -> str:
    return f'<span className="{classes}">'


def span(classes: str, text: str) -> str:
    return f"{span_open(classes)}{text}</span>"


def parameter_list_context(
    node: nodes.Element, opening: str, closing: str
) -> ParameterListContext:
    if not is_multiline(node):
        return ParameterListContext(
            span("sig-paren", opening), span("sig-paren", closing), ", "
        )
    return ParameterListContext(
        span("sig-paren", opening) + span_open("sig-params"),
        "</span>" + span("sig-paren", closing),
        ",<br />",
    )


def signature_context(node: nodes.Node) -> SubContext:
    for kind, opening, closing in BRACKETS:
        if isinstance(node, kind):
            return parameter_list_context(node, opening, closing)
    if isinstance(node, addnodes.desc_returns):
        return WrappedContext(f" → {span_open('sig-return')}", "</span>")
    classes = signature_classes(node)
    return WrappedContext(span_open(classes), "</span>") if classes else SubContext()


def signature_classes(node: nodes.Node) -> str:
    named = next(
        (name for kind, name in SIGNATURE_CLASSES if isinstance(node, kind)), None
    )
    if named or not isinstance(node, nodes.Element):
        return named or ""
    classes: list[str] = node.get("classes", [])
    return " ".join(CLASS_ALIASES.get(name, name) for name in classes)


class SignatureMixin(ApiObjectsMixin):
    def __init__(self, document: nodes.document, builder):
        super().__init__(document, builder)
        self.in_signature = False

    def visit_desc_signature(self, node: addnodes.desc_signature) -> None:
        if self.current is not None:
            self.in_signature = True
            ids = node.get("ids") or []
            module = node.get("module") or ""
            fullname = node.get("fullname") or ""
            props = {
                "id": ids[0] if ids else None,
                "source": self.source_url(module, fullname),
            }
            self._push_context(SignatureContext(props))
        else:
            super().visit_desc_signature(node)

    def depart_desc_signature(self, node: addnodes.desc_signature) -> None:
        self.in_signature = False
        self._pop_context()

    def dispatch_visit(self, node: nodes.Node) -> None:
        if not self.in_signature or isinstance(node, SIGNATURE_PASSTHROUGH):
            super().dispatch_visit(node)
            return
        self._push_context(signature_context(node))

    def dispatch_departure(self, node: nodes.Node) -> None:
        if not self.in_signature or isinstance(node, SIGNATURE_PASSTHROUGH):
            super().dispatch_departure(node)
            return
        self._pop_context()

    def source_url(self, module: str, fullname: str) -> str | None:
        resolve = getattr(self.config, "linkcode_resolve", None)
        if not callable(resolve):
            return None
        url = resolve("py", {"module": module, "fullname": fullname})
        return url if isinstance(url, str) else None
