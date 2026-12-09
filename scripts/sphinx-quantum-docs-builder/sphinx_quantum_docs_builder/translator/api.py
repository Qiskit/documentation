from docutils import nodes
from sphinx import addnodes
from sphinx.domains import python
from sphinx.util import logging

from sphinx_quantum_docs_builder.mdx import escape_mdx_chars
from sphinx_quantum_docs_builder.translator.fields import FieldListMixin
from sphinx_quantum_docs_builder.translator.objects import ApiObject
from sphinx_quantum_docs_builder.translator.signatures import (
    SignatureMixin,
    signature_defaults,
)

logger = logging.getLogger(__name__)

COMPONENTS = (
    (python.PyClasslike, "ApiClass"),
    (python.PyFunction, "ApiFunction"),
    (python.PyMethod, "ApiFunction"),
    (python.PyProperty, "ApiAttribute"),
    (python.PyAttribute, "ApiAttribute"),
    (python.PyVariable, "ApiAttribute"),
)
MAX_HEADING_LEVEL = 6
MEMBER_NODES = (nodes.rubric, addnodes.desc, nodes.transition)


def is_page_subject(node: addnodes.desc, names: set[str]) -> bool:
    section = node.parent
    if not isinstance(section, nodes.section):
        return False
    title = section.children[0] if section.children else None
    if not isinstance(title, nodes.title) or title.astext() not in names:
        return False
    return sum(isinstance(child, addnodes.desc) for child in section.children) == 1


class ApiMixin(SignatureMixin, FieldListMixin):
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
        if component is None:
            self.objects.append(None)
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
        name = signature.next_node(addnodes.desc_name)
        page_subject = name is not None and is_page_subject(
            node, {name.astext(), qualified}
        )
        self.objects.append(
            ApiObject(component, signature_defaults(signature), page_subject)
        )
        ids = signature.get("ids") or []
        if not page_subject and ids and name:
            level = min(
                self.status.section_level + len(self.objects), MAX_HEADING_LEVEL
            )
            self.add_block(f"{'#' * level} {escape_mdx_chars(name.astext())}")
        self.add_block(f"<{component}>")

    def depart_desc(self, node: addnodes.desc) -> None:
        current = self.objects.pop()
        if current is not None and not current.page_subject:
            self.add_block(f"</{current.component}>")

    def visit_desc_content(self, node: addnodes.desc_content) -> None:
        current = self.current
        if current is None:
            return
        split = next(
            (
                index
                for index, child in enumerate(node.children)
                if isinstance(child, MEMBER_NODES)
            ),
            len(node.children),
        )
        tail = node.children[split:]
        fields = [child for child in tail if isinstance(child, nodes.field_list)]
        body = node.children[:split] + fields
        tail = [child for child in tail if child not in fields]
        if body:
            self.render_region("ApiBody", body)
        if current.page_subject:
            self.add_block(f"</{current.component}>")
            for child in tail:
                child.walkabout(self)
        elif tail:
            self.render_region("ApiMembers", tail)
        raise nodes.SkipNode

    def render_region(self, component: str, children: list[nodes.Node]) -> None:
        self.add_block(f"<{component}>")
        for child in children:
            child.walkabout(self)
        self.add_block(f"</{component}>")
