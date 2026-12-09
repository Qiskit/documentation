from dataclasses import dataclass

from docutils import nodes

from sphinx_quantum_docs_builder.translator.core import CoreMixin


@dataclass
class ApiObject:
    component: str
    defaults: dict[str, str]
    page_subject: bool = False


class ApiObjectsMixin(CoreMixin):
    def __init__(self, document: nodes.document, builder):
        super().__init__(document, builder)
        self.objects: list[ApiObject | None] = []

    @property
    def current(self) -> ApiObject | None:
        return self.objects[-1] if self.objects else None
