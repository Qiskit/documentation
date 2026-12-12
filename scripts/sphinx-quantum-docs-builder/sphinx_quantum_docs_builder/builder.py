import json
from pathlib import Path

from docutils import nodes
from docutils.io import StringOutput
from sphinx import addnodes
from sphinx.errors import ExtensionError
from sphinx.util import logging
from sphinx.util.osutil import copyfile
from sphinx_markdown_builder import MarkdownBuilder
from sphinx_markdown_builder.writer import MarkdownWriter

from sphinx_quantum_docs_builder.manifest import MANIFEST_FILE, manifest
from sphinx_quantum_docs_builder.mdx import IMAGE_DIR, page_uri
from sphinx_quantum_docs_builder.pages import page_description, page_title
from sphinx_quantum_docs_builder.translator import QuantumDocsTranslator

logger = logging.getLogger(__name__)


class QuantumDocsBuilder(MarkdownBuilder):
    name = "quantum-docs"
    format = "mdx"
    epilog = "The MDX files are in %(outdir)s."
    out_suffix = ".mdx"
    default_translator_class = QuantumDocsTranslator
    supported_image_types = ["image/svg+xml", "image/png", "image/gif", "image/jpeg"]
    writer: MarkdownWriter

    def init(self):
        super().init()
        self.out_suffix = ".mdx"

    def get_target_uri(self, docname: str, typ: str | None = None) -> str:
        return docname

    def get_relative_uri(self, from_: str, to: str, typ: str | None = None) -> str:
        return page_uri(to)

    def output_path(self, docname: str) -> Path:
        return Path(self.outdir, docname + self.out_suffix)

    def frontmatter(self, docname: str, doctree: nodes.document) -> str:
        title = page_title(self.env, docname)
        fields = {}
        if title is None:
            logger.warning(
                "document has no title; frontmatter title omitted",
                type="quantum-docs",
                subtype="no_title",
                location=docname,
            )
        else:
            fields["title"] = title
        description = page_description(doctree)
        if description is not None:
            fields["description"] = description
        if next(doctree.findall(addnodes.desc), None) is not None:
            fields["in_page_toc_min_heading_level"] = 1
        lines = [
            f"{key}: {json.dumps(value, ensure_ascii=False)}"
            for key, value in fields.items()
        ]
        return "\n".join(["---", *lines, "---", ""])

    def write_doc_serialized(self, docname: str, doctree: nodes.document) -> None:
        self.post_process_images(doctree)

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
        path.write_text(
            self.frontmatter(docname, doctree) + "\n" + body, encoding="utf-8"
        )

    def copy_images(self) -> None:
        if self.images:
            Path(self.outdir, IMAGE_DIR).mkdir(parents=True, exist_ok=True)
        for source, name in self.images.items():
            try:
                copyfile(
                    Path(self.srcdir, source),
                    Path(self.outdir, IMAGE_DIR, name),
                    force=True,
                )
            except OSError as error:
                logger.warning(
                    "cannot copy image %s: %s",
                    source,
                    error,
                    type="quantum-docs",
                    subtype="image",
                )

    def write_manifest(self) -> None:
        path = Path(self.outdir, MANIFEST_FILE)
        content = json.dumps(
            manifest(self.env, self.config.release), indent=2, ensure_ascii=False
        )
        path.write_text(content + "\n", encoding="utf-8")

    def finish(self) -> None:
        super().finish()
        self.copy_images()
        self.write_manifest()
