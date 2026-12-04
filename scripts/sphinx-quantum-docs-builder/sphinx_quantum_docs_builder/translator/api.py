from docutils import nodes
from sphinx import addnodes
from sphinx.domains import python
from sphinx.util import logging
from sphinx_markdown_builder.contexts import NoLineBreakContext, SubContextParams
from sphinx_markdown_builder.translator import MarkdownTranslator

from sphinx_quantum_docs_builder.mdx import jsx_props

logger = logging.getLogger(__name__)

COMPONENTS = (
    (python.PyClasslike, "Class"),
    (python.PyFunction, "Function"),
    (python.PyMethod, "Function"),
    (python.PyProperty, "Attribute"),
    (python.PyAttribute, "Attribute"),
    (python.PyVariable, "Attribute"),
)


class SignatureContext(NoLineBreakContext):
    def __init__(self):
        super().__init__(" ", SubContextParams(2, 2))

    def make(self):
        return f"<Signature>{super().make()}</Signature>"


class ApiMixin(MarkdownTranslator):
    def __init__(self, document: nodes.document, builder):
        super().__init__(document, builder)
        self.components: list[str | None] = []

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
        self.components.append(component)
        if component is None:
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
        dedicated = (self.builder.current_doc_name or "").split("/")[-1] == qualified
        ids = signature.get("ids") or []
        name = signature.next_node(addnodes.desc_name)
        props = {
            "id": ids[0] if ids else None,
            "name": name.astext() if name else None,
            "github": self.github_url(module, fullname),
            "isDedicatedPage": dedicated,
        }
        self.add(f"<{component} {jsx_props(props)}>", prefix_eol=2, suffix_eol=2)

    def depart_desc(self, node: addnodes.desc) -> None:
        component = self.components.pop()
        if component is not None:
            self.add(f"</{component}>", prefix_eol=2, suffix_eol=2)
        self._pop_status()

    def visit_desc_signature(self, node: addnodes.desc_signature) -> None:
        if self.components and self.components[-1]:
            self._push_context(SignatureContext())
        else:
            super().visit_desc_signature(node)

    def depart_desc_signature(self, node: addnodes.desc_signature) -> None:
        self._pop_context()

    def github_url(self, module: str, fullname: str) -> str | None:
        resolve = getattr(self.config, "linkcode_resolve", None)
        if not callable(resolve):
            return None
        url = resolve("py", {"module": module, "fullname": fullname})
        return url if isinstance(url, str) else None
