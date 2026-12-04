import json
from collections import defaultdict
from pathlib import Path

from docutils import nodes
from docutils.io import StringOutput
from sphinx import addnodes
from sphinx.errors import ExtensionError
from sphinx.util import logging
from sphinx_markdown_builder import MarkdownBuilder
from sphinx_markdown_builder.builder import get_mod_time_if_exists
from sphinx_markdown_builder.writer import MarkdownWriter

from sphinx_quantum_docs_builder.translator import QuantumDocsTranslator

logger = logging.getLogger(__name__)

NO_TITLE = "<no title>"
STUBS_PREFIX = "stubs/"
PAGE_SCHEME = "page://"
MANIFEST_FILE = "manifest.json"


class QuantumDocsBuilder(MarkdownBuilder):
    name = "quantum-docs"
    format = "mdx"
    epilog = "The MDX files are in %(outdir)s."
    out_suffix = ".mdx"
    default_translator_class = QuantumDocsTranslator
    writer: MarkdownWriter

    def init(self):
        super().init()
        self.out_suffix = ".mdx"

    def page_id(self, docname: str) -> str:
        return docname.removeprefix(STUBS_PREFIX)

    def get_target_uri(self, docname: str, typ: str | None = None) -> str:
        return self.page_id(docname)

    def get_relative_uri(self, from_: str, to: str, typ: str | None = None) -> str:
        return PAGE_SCHEME + self.page_id(to)

    def output_path(self, docname: str) -> Path:
        return Path(self.outdir, self.page_id(docname) + self.out_suffix)

    def _get_target_mtime(self, doc_name: str):
        return get_mod_time_if_exists(self.output_path(doc_name), log_error=False)

    def prepare_writing(self, docnames: set[str]) -> None:
        by_output = defaultdict(list)
        for docname in self.env.found_docs:
            by_output[self.output_path(docname)].append(docname)
        collisions = sorted(
            (path.relative_to(self.outdir).as_posix(), sorted(names))
            for path, names in by_output.items()
            if len(names) > 1
        )
        if collisions:
            lines = [f"  {path}: {', '.join(names)}" for path, names in collisions]
            raise ExtensionError(
                "documents map to the same output file:\n" + "\n".join(lines),
                modname=__name__,
            )
        super().prepare_writing(docnames)

    def title(self, docname: str) -> str | None:
        node = self.env.titles.get(docname)
        text = node.astext().strip() if node is not None else ""
        return text if text and text != NO_TITLE else None

    def frontmatter(self, docname: str) -> str:
        title = self.title(docname)
        fields = {}
        if title is None:
            logger.warning(
                "document has no title; frontmatter title and description omitted",
                type="quantum-docs",
                subtype="no_title",
                location=docname,
            )
        else:
            fields["title"] = title
            fields["description"] = f"API reference for {title}"
        lines = [
            f"{key}: {json.dumps(value, ensure_ascii=False)}"
            for key, value in fields.items()
        ]
        return "\n".join(["---", *lines, "---", ""])

    def write_doc(self, docname: str, doctree: nodes.document) -> None:
        self.current_doc_name = docname
        self.sec_numbers = self.env.toc_secnumbers.get(docname, {})
        destination = StringOutput(encoding="utf-8")
        self.writer.write(doctree, destination)
        body = self.writer.output
        if body is None:
            raise ExtensionError(f"no output written for {docname}", modname=__name__)
        path = self.output_path(docname)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.frontmatter(docname) + "\n" + body, encoding="utf-8")

    def toctree_entry(self, docname: str, title: str | None, ref: str) -> dict:
        if ref == "self":
            entry = {"page": self.page_id(docname)}
        elif ref in self.env.found_docs:
            entry = {"page": self.page_id(ref)}
        else:
            entry = {"url": ref}
        if title and title.strip():
            entry["title"] = title.strip()
        return entry

    def toctrees(self, docname: str) -> list[dict]:
        doctree = self.env.get_doctree(docname)
        return [
            {
                "caption": node.get("caption"),
                "entries": [self.toctree_entry(docname, title, ref) for title, ref in node["entries"]],
            }
            for node in doctree.findall(addnodes.toctree)
        ]

    def manifest(self) -> dict:
        pages = {}
        for docname in sorted(self.env.found_docs, key=self.page_id):
            page: dict = {}
            title = self.title(docname)
            if title is not None:
                page["title"] = title
            toctrees = self.toctrees(docname)
            if toctrees:
                page["toctrees"] = toctrees
            pages[self.page_id(docname)] = page
        return {"pages": pages}

    def finish(self) -> None:
        super().finish()
        path = Path(self.outdir, MANIFEST_FILE)
        path.write_text(json.dumps(self.manifest(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
