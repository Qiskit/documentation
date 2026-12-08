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


def is_page_subject(node: addnodes.desc, names: set[str]) -> bool:
    section = node.parent
    if not isinstance(section, nodes.section):
        return False
    title = next(section.findall(nodes.title), None)
    if title is None or title.astext() not in names:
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
        self._push_status(desc_type=node.get("desctype", ""))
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
        dedicated = name is not None and is_page_subject(
            node, {name.astext(), qualified}
        )
        has_header = dedicated and component == "ApiClass"
        self.objects.append(
            ApiObject(component, signature_defaults(signature), has_header)
        )
        ids = signature.get("ids") or []
        if not dedicated and ids and name:
            level = min(
                self.status.section_level + len(self.objects), MAX_HEADING_LEVEL
            )
            self.add_block(f"{'#' * level} {escape_mdx_chars(name.astext())}")
        if has_header:
            self.add_block("<ApiClassHeader>")
        else:
            self.add_block(f"<{component}>")

    def depart_desc(self, node: addnodes.desc) -> None:
        current = self.objects.pop()
        if current is not None and not current.header:
            self.add_block(f"</{current.component}>")
        self._pop_status()

    def visit_desc_content(self, node: addnodes.desc_content) -> None:
        if self.current is None or not self.current.header:
            return
        members = [
            child
            for child in node.children
            if isinstance(child, (nodes.rubric, addnodes.desc, nodes.transition))
        ]
        split = node.index(members[0]) if members else len(node.children)
        head, tail = node.children[:split], node.children[split:]
        fields = [child for child in tail if isinstance(child, nodes.field_list)]
        for child in head + fields:
            child.walkabout(self)
        self.add_block("</ApiClassHeader>")
        for child in tail:
            if child not in fields:
                child.walkabout(self)
        raise nodes.SkipNode
