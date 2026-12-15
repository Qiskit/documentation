from docutils import nodes
from sphinx import addnodes
from sphinx.environment import BuildEnvironment
from sphinx.util.docfields import Field, GroupedField


def doc_fields(env: BuildEnvironment) -> list[Field]:
    return [
        field
        for domain in env.domains.values()
        for directive in domain.directives.values()
        for field in getattr(directive, "doc_field_types", [])
    ]


def label_fields(env: BuildEnvironment) -> dict[str, Field]:
    return {str(field.label): field for field in doc_fields(env)}


def field_items(
    body: nodes.field_body, fields: dict[str, Field]
) -> nodes.bullet_list | None:
    if not isinstance(body.parent, nodes.field) or len(body.children) != 1:
        return None
    field = fields.get(body.parent[0].astext())
    if field is None:
        return None
    child = body[0]
    if field.name == "returntype":
        if not isinstance(child, nodes.paragraph):
            return None
        return nodes.bullet_list("", nodes.list_item("", child.deepcopy()))
    if not isinstance(field, GroupedField):
        return None
    paragraphs = item_paragraphs(child)
    if paragraphs is None:
        return None
    bullets = nodes.bullet_list()
    for paragraph in paragraphs:
        item = split_item(paragraph)
        if item is None:
            return None
        name, types, description = item
        heading = nodes.paragraph("", "", name)
        if types:
            heading += nodes.Text(": ")
            heading.extend(types)
        bullets += nodes.list_item("", heading, *as_blocks(description))
    return bullets


def item_paragraphs(node: nodes.Node) -> list[nodes.paragraph] | None:
    if isinstance(node, nodes.paragraph):
        return [node]
    if not isinstance(node, nodes.bullet_list):
        return None
    paragraphs = []
    for item in node.children:
        if not isinstance(item, nodes.list_item) or len(item.children) != 1:
            return None
        first = item[0]
        if not isinstance(first, nodes.paragraph):
            return None
        paragraphs.append(first)
    return paragraphs


def split_item(
    paragraph: nodes.paragraph,
) -> tuple[nodes.Node, list[nodes.Node], list[nodes.Node]] | None:
    children = list(paragraph.children)
    if not children or not is_name(children[0]):
        return None
    index = 1
    types = []
    if index < len(children) and is_text(children[index], " ("):
        close = next(
            (
                i
                for i in range(index + 1, len(children))
                if is_text(children[i], ")")
                and (i + 1 == len(children) or is_separator(children[i + 1]))
            ),
            None,
        )
        if close is None:
            return None
        types = children[index + 1 : close]
        index = close + 1
    if index == len(children):
        return children[0], types, []
    if not is_separator(children[index]):
        return None
    return children[0], types, children[index + 1 :]


def as_blocks(children: list[nodes.Node]) -> list[nodes.Node]:
    blocks: list[nodes.Node] = []
    paragraph = None
    for child in children:
        if isinstance(child, (nodes.Text, nodes.Inline)):
            if paragraph is None:
                if isinstance(child, nodes.Text) and not child.strip():
                    continue
                paragraph = nodes.paragraph()
                blocks.append(paragraph)
            paragraph += child
        else:
            blocks.append(child)
            paragraph = None
    return blocks


def is_name(node: nodes.Node) -> bool:
    if isinstance(node, addnodes.literal_strong):
        return True
    return (
        isinstance(node, (nodes.reference, addnodes.pending_xref))
        and len(node.children) == 1
        and isinstance(node[0], addnodes.literal_strong)
    )


def is_text(node: nodes.Node, value: str) -> bool:
    return isinstance(node, nodes.Text) and node.astext() == value


def is_separator(node: nodes.Node) -> bool:
    return isinstance(node, nodes.Text) and node.astext() in (" -- ", " – ")
