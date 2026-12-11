# This code is a Qiskit project.
#
# (C) Copyright IBM 2025.
#
# This code is licensed under the Apache License, Version 2.0. You may
# obtain a copy of this license in the LICENSE file in the root directory
# of this source tree or at http://www.apache.org/licenses/LICENSE-2.0.
#
# Any modifications or derivative works of this code must retain this
# copyright notice, and modified files need to carry a notice indicating
# that they have been altered from the originals.

"""
Check all notebooks are listed on the tutorials index page or a domain
overview page (as a Markdown link or a Card), and that their titles match the
titles in the notebook.
"""

from pathlib import Path
from dataclasses import dataclass
import json
import re
from typing import Iterator

TUTORIALS_ROOT = Path("docs/tutorials")
INDEX_PAGE = Path("docs/tutorials/index.mdx")
TOC_FILE = Path("docs/tutorials/_toc.json")

@dataclass
class Link:
    link_text: str
    href: str

    def __str__(self) -> str:
        return f"[{self.link_text}]({self.href})"

def is_hidden(path: Path) -> bool:
    """Filter out .ipynb-checkpoint files"""
    return any(part.startswith(".") for part in path.parts)

def is_asset(path: Path) -> bool:
    """Filter out notebooks that back an MDX tutorial, such as assets/sqdrift/sqdrift.ipynb"""
    return (TUTORIALS_ROOT / "assets") in path.parents

def get_notebook_title(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    info_message = "Check the MDX guide (https://github.com/Qiskit/documentation/blob/main/mdx-guide.md#page-metadata) for more information."

    first_md_cell = next((item for item in data['cells'] if item['cell_type'] == 'markdown'), None)
    if first_md_cell is None:
        raise Exception(f"{path}: Make sure your notebook defined the metadata in a markdown cell! {info_message}")

    if first_md_cell['source'][0] != '---\n':
        raise Exception(f"{path}: The metadata must be defined at the top of the first markdown cell! {info_message}")

    title_line = next((item for item in first_md_cell['source'] if item.startswith("title:")), None)
    if title_line is None:
        raise Exception(f"{path}: Make sure your notebook has a 'title' in the metadata! {info_message}")

    title_text = title_line.split("title:", 1)[1].strip()
    # YAML titles that contain a colon must be quoted; the quotes are not part of the title.
    if len(title_text) >= 2 and title_text[0] == title_text[-1] and title_text[0] in "\"'":
        title_text = title_text[1:-1]
    if not title_text:
        raise Exception(f"{path}: Make sure your notebook's 'title' is not empty! {info_message}")

    return title_text

def get_expected_links() -> Iterator[Link]:
    notebook_paths = TUTORIALS_ROOT.rglob("**/*.ipynb")
    return (
        Link(
            href=f"/{path.with_suffix('').as_posix()}",
            link_text=get_notebook_title(path)
        )
        for path in notebook_paths
        if not is_hidden(path) and not is_asset(path)
    )

def get_overview_pages() -> list[Path]:
    """The tutorials index plus every domain overview page, which are the
    entries titled "Overview" in the tutorials left nav and in the left nav
    of any tutorials subsite (a folder in docs/tutorials with its own _toc.json)."""
    pages = [INDEX_PAGE]

    def walk(node: dict) -> None:
        for child in node.get("children", []):
            url = child.get("url", "")
            if child.get("title") == "Overview" and url.startswith("/docs/tutorials/"):
                page = Path(url.lstrip("/") + ".mdx")
                if not page.exists():
                    page = Path(url.lstrip("/")) / "index.mdx"
                if page not in pages:
                    pages.append(page)
            walk(child)

    for toc_file in [TOC_FILE, *sorted(TUTORIALS_ROOT.glob("*/_toc.json"))]:
        walk(json.loads(toc_file.read_text(encoding="utf-8")))
    return pages

def extract_markdown_links(md: str) -> list[Link]:
    link_regex = r"\[([^\]]*)\]\(([^\)]+)\)"
    card_regex = r"<Card\s[^>]*?title=\"([^\"]*)\"[^>]*?href=\"([^\"]*)\""
    return [
        Link(
            link_text=match[0].strip(),
            href=match[1].strip(),
        )
        for match in re.findall(link_regex, md) + re.findall(card_regex, md, re.S)
    ]

def check_link(expected_link: Link, found_links: list[Link]) -> tuple[bool, str]:
    links_with_matching_hrefs = [link for link in found_links if link.href == expected_link.href]
    if not links_with_matching_hrefs:
        return (False, f"* Expected to find link '{expected_link}'")

    bad_link_texts = [
        link for link in links_with_matching_hrefs
        if link.link_text != expected_link.link_text
    ]

    if bad_link_texts:
        msg = f"* The following links have incorrect link texts, should be '{expected_link.link_text}' (pay attention to capitalization):\n   * "
        msg += "\n   * ".join(map(str, bad_link_texts))
        return (False, msg)

    return (True, '')


def main() -> None:
    overview_pages = get_overview_pages()
    found_links = [
        link
        for page in overview_pages
        for link in extract_markdown_links(page.read_text(encoding="utf-8"))
    ]

    results = [
        check_link(expected_link, found_links)
        for expected_link in get_expected_links()
    ]

    problems = [
        problem
        for ok, problem in results
        if not ok
    ]

    if not problems:
        return

    print(
        f"\n\n❌ Found the following problems in the tutorials overview pages ({', '.join(map(str, overview_pages))}):\n\n"
        + '\n\n'.join(map(str, problems))
        +"\n\n"
    )
    raise SystemExit(1)

if __name__ == "__main__":
    main()
