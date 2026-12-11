from docutils import nodes
from sphinx import addnodes
from sphinx_markdown_builder.contexts import (
    CommaSeparatedContext,
    SubContextParams,
    WrappedContext,
)
from sphinx_markdown_builder.translator import pushing_context

from sphinx_quantum_docs_builder.mdx import open_tag
from sphinx_quantum_docs_builder.translator.core import CoreMixin


class SignatureMixin(CoreMixin):
    @pushing_context
    def visit_desc_signature(self, node: addnodes.desc_signature) -> None:
        if self.current is None:
            super().visit_desc_signature(node)
            return
        first = node.parent.next_node(addnodes.desc_signature) is node
        module = node.get("module") or ""
        fullname = node.get("fullname") or ""
        source = self.source_url(module, fullname) if first else None
        tag = open_tag("ApiSignature", {"source": source})
        self._push_context(
            WrappedContext(tag, "</ApiSignature>", params=SubContextParams(2, 2))
        )

    # Renders `get(k[, d])`: reopens the previous parameter slot so the brackets
    # attach to it (sets sphinx-markdown-builder's internal `is_parameter`).
    # Outside a parameter list, only wraps in brackets.
    def visit_desc_optional(self, node: addnodes.desc_optional) -> None:
        prefix = "["
        if isinstance(self.ctx, CommaSeparatedContext):
            parameters = self.ctx
            if parameters.parameters:
                prefix = "[, "
                parameters.is_parameter = True
            else:
                parameters.enter_parameter()
        self._push_context(WrappedContext(prefix, "]"))
        self._push_context(CommaSeparatedContext(", "))

    # Closes the slot only if visit used a parameter list.
    def depart_desc_optional(self, node: addnodes.desc_optional) -> None:
        self._pop_context(count=2)
        if isinstance(self.ctx, CommaSeparatedContext):
            self.ctx.exit_parameter()

    def source_url(self, module: str, fullname: str) -> str | None:
        resolve = getattr(self.config, "linkcode_resolve", None)
        if not callable(resolve):
            return None
        url = resolve("py", {"module": module, "fullname": fullname})
        return url if isinstance(url, str) else None
