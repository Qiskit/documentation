from sphinx import addnodes
from sphinx.environment import BuildEnvironment

from sphinx_quantum_docs_builder.pages import page_title

MANIFEST_FILE = "manifest.json"


def toctree_entry(
    env: BuildEnvironment, docname: str, title: str | None, ref: str
) -> dict:
    if ref == "self":
        entry = {"page": docname}
    elif ref in env.found_docs:
        entry = {"page": ref}
    else:
        entry = {"url": ref}
    if title and title.strip():
        entry["title"] = title.strip()
    return entry


def toctrees(env: BuildEnvironment, docname: str) -> list[dict]:
    doctree = env.get_doctree(docname)
    return [
        {
            "caption": node.get("caption"),
            "entries": [
                toctree_entry(env, docname, title, ref)
                for title, ref in node["entries"]
            ],
        }
        for node in doctree.findall(addnodes.toctree)
    ]


def manifest(env: BuildEnvironment, release: str) -> dict:
    pages = {}
    for docname in sorted(env.found_docs):
        page: dict = {}
        title = page_title(env, docname)
        if title is not None:
            page["title"] = title
        trees = toctrees(env, docname)
        if trees:
            page["toctrees"] = trees
        pages[docname] = page
    return {"release": release, "pages": pages}
