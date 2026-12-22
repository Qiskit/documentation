from docutils import nodes
from sphinx import addnodes
from sphinx.domains import python

from sphinx_quantum_docs_builder.mdx import escape_mdx_chars, open_tag
from sphinx_quantum_docs_builder.translator.core import HEADING_LEVELS
from sphinx_quantum_docs_builder.translator.signatures import SignatureMixin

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
    invisible = (
        nodes.title,
        nodes.target,
        nodes.comment,
        nodes.substitution_definition,
        addnodes.index,
    )
    content = [c for c in section.children if not isinstance(c, invisible)]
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
        self.levels: list[int | None] = []

    @property
    def current(self) -> int | None:
        return self.levels[-1] if self.levels else None

    def is_api_object(self, node: addnodes.desc) -> bool:
        if node.get("domain") != "py":
            return False
        directive = self.builder.env.get_domain("py").directives.get(
            node.get("objtype", "")
        )
        api_directives = (
            python.PyClasslike,
            python.PyFunction,
            python.PyMethod,
            python.PyProperty,
            python.PyAttribute,
            python.PyVariable,
        )
        return directive is not None and issubclass(directive, api_directives)

    def visit_desc(self, node: addnodes.desc) -> None:
        signature = next(
            (c for c in node.children if isinstance(c, addnodes.desc_signature)), None
        )
        if not self.is_api_object(node) or signature is None:
            self.levels.append(None)
            super().visit_desc(node)
            return
        parent = next((lvl for lvl in reversed(self.levels) if lvl is not None), None)
        level = parent if parent is not None else self.status.section_level
        rubric = rubric_level(node)
        if rubric is not None:
            level = max(level, rubric)
        if has_toc_entry(node, signature) and not is_page_object(node):
            level += 1
            heading = "#" * min(level, max(HEADING_LEVELS))
            name = signature["_toc_parts"][-1]
            self.add_block(f"{heading} {escape_mdx_chars(name)}")
        self.levels.append(level)
        ids = signature.get("ids") or []
        self.add_block(open_tag("ApiObject", {"id": ids[0] if ids else None}))

    def depart_desc(self, node: addnodes.desc) -> None:
        if self.levels.pop() is None:
            self._pop_status()
            return
        self.add_block("</ApiObject>")
