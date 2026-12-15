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
    field = fields.get(body.parent[0].astext())
    if field is None or len(body.children) != 1:
        return None
    child = body[0]
    if field.name == "returntype":
        if not isinstance(child, nodes.paragraph):
            return None
        return nodes.bullet_list("", nodes.list_item("", child.deepcopy()))
    if not isinstance(field, GroupedField):
        return None
    if isinstance(child, nodes.paragraph):
        paragraphs = [child]
    elif isinstance(child, nodes.bullet_list) and all(
        len(item.children) == 1 and isinstance(item[0], nodes.paragraph)
        for item in child.children
    ):
        paragraphs = [item[0] for item in child.children]
    else:
        return None
    items = [split_item(paragraph) for paragraph in paragraphs]
    if any(item is None for item in items):
        return None
    bullets = nodes.bullet_list()
    for name, types, description in items:
        heading = nodes.paragraph("", "", name)
        if types:
            heading += nodes.Text(": ")
            heading.extend(types)
        bullets += nodes.list_item("", heading, *as_blocks(description))
    return bullets


def split_item(paragraph: nodes.paragraph):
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
