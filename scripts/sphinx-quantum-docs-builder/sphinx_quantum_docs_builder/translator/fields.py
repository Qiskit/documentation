from dataclasses import dataclass

from docutils import nodes
from sphinx import addnodes
from sphinx.locale import _
from sphinx_markdown_builder.contexts import SubContext

from sphinx_quantum_docs_builder.mdx import open_tag
from sphinx_quantum_docs_builder.translator.objects import ApiObjectsMixin

DASHES = {"--", "–", "—"}
EMPHASIS = (nodes.emphasis, nodes.strong)


@dataclass
class FieldItem:
    name: str | None
    type_nodes: list[nodes.Node]
    description: list[nodes.Node]


def field_paragraphs(body: nodes.field_body) -> list[nodes.paragraph] | None:
    if len(body.children) != 1:
        return None
    child = body.children[0]
    if isinstance(child, nodes.paragraph):
        return [child]
    if not isinstance(child, nodes.bullet_list):
        return None
    paragraphs: list[nodes.paragraph] = []
    for item in child.children:
        content = item.children if isinstance(item, nodes.Element) else []
        if len(content) != 1 or not isinstance(content[0], nodes.paragraph):
            return None
        paragraphs.append(content[0])
    return paragraphs


def is_dash(node: nodes.Node) -> bool:
    return isinstance(node, nodes.Text) and node.astext().strip() in DASHES


def parse_field_item(paragraph: nodes.paragraph) -> FieldItem | None:
    children = list(paragraph.children)
    if not children:
        return None
    head, rest = children[0], children[1:]
    name = None
    type_nodes: list[nodes.Node] = []
    if isinstance(head, addnodes.literal_strong):
        name = head.astext()
        if rest and isinstance(rest[0], nodes.Text) and rest[0].astext() == " (":
            close = next(
                (
                    index
                    for index, child in enumerate(rest)
                    if isinstance(child, nodes.Text) and child.astext() == ")"
                ),
                None,
            )
            if close is None:
                return None
            type_nodes, rest = rest[1:close], rest[close + 1 :]
    elif isinstance(head, (nodes.reference, addnodes.pending_xref)):
        type_nodes = [head]
    else:
        return None
    if rest:
        if not is_dash(rest[0]):
            return None
        rest = rest[1:]
    return FieldItem(name, type_nodes, rest)


def without_emphasis(children: list[nodes.Node]) -> list[nodes.Node]:
    container = nodes.inline("", "", *(child.deepcopy() for child in children))
    for kind in EMPHASIS:
        for node in list(container.findall(kind)):
            node.replace_self(node.children)
    return list(container.children)


def parse_field_items(body: nodes.field_body) -> list[FieldItem] | None:
    paragraphs = field_paragraphs(body)
    if paragraphs is None:
        return None
    items: list[FieldItem] = []
    for paragraph in paragraphs:
        item = parse_field_item(paragraph)
        if item is None:
            return None
        items.append(item)
    return items


class FieldListMixin(ApiObjectsMixin):
    def in_api_content(self, node: nodes.Element) -> bool:
        return (
            isinstance(node.parent, addnodes.desc_content) and self.current is not None
        )

    def visit_field_list(self, node: nodes.field_list) -> None:
        if not self.in_api_content(node):
            super().visit_field_list(node)
            return
        fields = [
            (field.children[0].astext(), body)
            for field in node.children
            if isinstance(field, nodes.field)
            and isinstance(body := field.children[1], nodes.field_body)
        ]
        bodies = dict(fields)
        returns, return_type = str(_("Returns")), str(_("Return type"))
        self.ensure_eol(2)
        for label, body in fields:
            if label == returns:
                self.render_returns(label, body, bodies.get(return_type))
            elif label == return_type:
                if returns not in bodies:
                    self.render_returns(returns, None, body)
            elif label == str(_("Yields")):
                self.render_returns(label, body, None)
            else:
                self.render_items(label, body)
        self.ensure_eol(2)
        raise nodes.SkipNode

    def render_inline(self, children: list[nodes.Node]) -> str:
        self._push_context(SubContext())
        for child in without_emphasis(children):
            child.walkabout(self)
        return self._ctx_queue.pop().make().strip()

    def render_description(self, children: list[nodes.Node]) -> None:
        if children:
            copies = [child.deepcopy() for child in children]
            nodes.paragraph("", "", *copies).walkabout(self)

    def open_field(self, name: str | None, type_text: str) -> None:
        default = self.current.defaults.get(name) if name and self.current else None
        self.add_block("<ApiField>")
        if name or default or type_text:
            tag = open_tag("ApiFieldSignature", {"name": name, "default": default})
            self.add_block(f"{tag}{type_text}</ApiFieldSignature>")

    def render_returns(
        self,
        label: str,
        body: nodes.field_body | None,
        type_body: nodes.field_body | None,
    ) -> None:
        type_paragraphs = field_paragraphs(type_body) if type_body is not None else None
        type_text = (
            self.render_inline(list(type_paragraphs[0].children))
            if type_paragraphs and len(type_paragraphs) == 1
            else ""
        )
        self.add_block(open_tag("ApiFields", {"label": label}))
        self.open_field(None, type_text)
        if body is not None:
            for child in body.children:
                child.walkabout(self)
        if type_body is not None and not type_text:
            for child in type_body.children:
                child.walkabout(self)
        self.add_block("</ApiField>")
        self.add_block("</ApiFields>")

    def render_items(self, label: str, body: nodes.field_body) -> None:
        items = parse_field_items(body)
        self.add_block(open_tag("ApiFields", {"label": label}))
        if not items:
            for child in body.children:
                child.walkabout(self)
        else:
            for item in items:
                self.open_field(item.name, self.render_inline(item.type_nodes))
                self.render_description(item.description)
                self.add_block("</ApiField>")
        self.add_block("</ApiFields>")
