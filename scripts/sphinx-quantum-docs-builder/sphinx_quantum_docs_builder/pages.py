from docutils import nodes
from sphinx.environment import BuildEnvironment

NO_TITLE = "<no title>"
DESCRIPTION_META = "description"


def page_title(env: BuildEnvironment, docname: str) -> str | None:
    node = env.titles.get(docname)
    text = node.astext().strip() if node is not None else ""
    return text if text and text != NO_TITLE else None


def page_description(doctree: nodes.document) -> str | None:
    return next(
        (
            " ".join(meta["content"].split())
            for meta in doctree.findall(nodes.meta)
            if meta.get("name") == DESCRIPTION_META and meta.get("content")
        ),
        None,
    )
