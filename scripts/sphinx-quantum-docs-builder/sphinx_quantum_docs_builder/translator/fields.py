from docutils import nodes
from sphinx import addnodes
from sphinx.environment import BuildEnvironment
from sphinx.util.docfields import Field, GroupedField, TypedField

SEPARATORS = (" -- ", " – ")


PARAMETERS_CLASS = "api-parameters"


def doc_fields(env: BuildEnvironment) -> list[Field]:
    return [
        field
        for domain in env.domains.values()
        for directive in domain.directives.values()
        for field in getattr(directive, "doc_field_types", [])
    ]


def type_field_labels(env: BuildEnvironment) -> set[str]:
    return {
        str(field.label)
        for field in doc_fields(env)
        if not isinstance(field, GroupedField) and field.bodyrolename
    }


def parameter_field_labels(env: BuildEnvironment) -> set[str]:
    return {
        str(field.label)
        for field in doc_fields(env)
        if isinstance(field, TypedField)
    }


def field_definitions(
    body: nodes.field_body, type_labels: set[str], parameter_labels: set[str]
) -> nodes.definition_list | None:
    if len(body.children) != 1:
        return None
    child = body[0]
    if body.parent[0].astext() in type_labels and isinstance(child, nodes.paragraph):
        term = nodes.term("", "", *child.children)
        return nodes.definition_list("", nodes.definition_list_item("", term))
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
    definitions = nodes.definition_list()
    if body.parent[0].astext() in parameter_labels:
        definitions["classes"].append(PARAMETERS_CLASS)
    for name, types, description in items:
        term = nodes.term("", "", name)
        if types:
            term += nodes.Text(": ")
            term.extend(types)
        item = nodes.definition_list_item("", term)
        if description:
            item += nodes.definition("", *as_blocks(description))
        definitions += item
    return definitions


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
    return isinstance(node, nodes.Text) and node.astext() in SEPARATORS
