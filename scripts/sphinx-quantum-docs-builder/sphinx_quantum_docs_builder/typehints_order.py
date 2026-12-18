# Workaround for https://github.com/sphinx-doc/sphinx/issues/14933: with
# autodoc_typehints = "description", Sphinx inserts a generated Parameters list
# after a template rubric (e.g. Attributes). Moves that generated list before the
# rubric. Field lists written in docstrings are never moved.
from docutils import nodes
from sphinx.application import Sphinx

from sphinx_quantum_docs_builder import __version__

AUTODOC_PRIORITY = 500

contents_without_field_list: set[int] = set()


def note_missing_field_list(
    app: Sphinx, domain: str, objtype: str, content: nodes.Element
) -> None:
    if not any(isinstance(child, nodes.field_list) for child in content.children):
        contents_without_field_list.add(id(content))


def move_generated_field_list(
    app: Sphinx, domain: str, objtype: str, content: nodes.Element
) -> None:
    if id(content) not in contents_without_field_list:
        return
    contents_without_field_list.discard(id(content))
    for index, child in enumerate(content.children):
        if not isinstance(child, nodes.field_list):
            continue
        if index > 0 and isinstance(content[index - 1], nodes.rubric):
            content.remove(child)
            content.insert(index - 1, child)
        return


def setup(app: Sphinx) -> dict:
    app.connect(
        "object-description-transform",
        note_missing_field_list,
        priority=AUTODOC_PRIORITY - 1,
    )
    app.connect(
        "object-description-transform",
        move_generated_field_list,
        priority=AUTODOC_PRIORITY + 1,
    )
    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
