from dataclasses import dataclass

from docutils import nodes
from sphinx import addnodes
from sphinx.domains import python

from sphinx_quantum_docs_builder.mdx import escape_mdx_chars, open_tag
from sphinx_quantum_docs_builder.translator.core import HEADING_LEVELS
from sphinx_quantum_docs_builder.translator.signatures import SignatureMixin

COMPONENTS = (
    (python.PyClasslike, "ApiClass"),
    (python.PyFunction, "ApiFunction"),
    (python.PyMethod, "ApiFunction"),
    (python.PyProperty, "ApiAttribute"),
    (python.PyAttribute, "ApiAttribute"),
    (python.PyVariable, "ApiAttribute"),
)
MAX_HEADING_LEVEL = 6
INVISIBLE = (
    nodes.title,
    nodes.target,
    nodes.comment,
    nodes.substitution_definition,
    addnodes.index,
)


@dataclass
class ApiObject:
    component: str
    level: int


def has_toc_entry(node: addnodes.desc, signature: addnodes.desc_signature) -> bool:
    return bool(
        signature.get("_toc_name")
        and signature.get("ids")
        and not node.get("no-contents-entry")
    )


def is_page_object(node: addnodes.desc) -> bool:
    section = node.parent
    if not isinstance(section, nodes.section) or not isinstance(
        section.parent, nodes.document
    ):
        return False
    content = [c for c in section.children if not isinstance(c, INVISIBLE)]
    return content == [node]


def rubric_level(node: addnodes.desc) -> int | None:
    siblings = node.parent.children[: node.parent.index(node)]
    return next(
        (
            sibling["heading-level"]
            for sibling in reversed(siblings)
            if isinstance(sibling, nodes.rubric)
            and sibling.get("heading-level") in HEADING_LEVELS
        ),
        None,
    )


class ApiMixin(SignatureMixin):
    def __init__(self, document: nodes.document, builder):
        super().__init__(document, builder)
        self.objects: list[ApiObject | None] = []

    @property
    def current(self) -> ApiObject | None:
        return self.objects[-1] if self.objects else None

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
        component = self.component_for(node)
        signature = next(
            (c for c in node.children if isinstance(c, addnodes.desc_signature)), None
        )
        if component is None or signature is None:
            self.objects.append(None)
            super().visit_desc(node)
            return
        parent = next((o for o in reversed(self.objects) if o is not None), None)
        level = parent.level if parent else self.status.section_level
        rubric = rubric_level(node)
        if rubric is not None:
            level = max(level, rubric)
        if has_toc_entry(node, signature) and not is_page_object(node):
            level += 1
            heading = "#" * min(level, MAX_HEADING_LEVEL)
            name = signature["_toc_parts"][-1]
            self.add_block(f"{heading} {escape_mdx_chars(name)}")
        self.objects.append(ApiObject(component, level))
        ids = signature.get("ids") or []
        self.add_block(open_tag(component, {"id": ids[0] if ids else None}))

    def depart_desc(self, node: addnodes.desc) -> None:
        current = self.objects.pop()
        if current is None:
            self._pop_status()
            return
        self.add_block(f"</{current.component}>")
