from sphinx_build import BuildProject


def test_writes_one_page_per_document_at_its_docname(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. toctree::\n\n   guide\n   sub/page\n",
            "guide.rst": "Guide\n=====\n",
            "sub/page.rst": "Page\n====\n",
        }
    )
    assert result.files() == [
        "guide.mdx",
        "index.mdx",
        "manifest.json",
        "sub/page.mdx",
    ]


def test_page_is_frontmatter_then_blank_line_then_body(build: BuildProject) -> None:
    result = build({"index.rst": "Title\n=====\n\nBody.\n"})
    assert result.mdx() == '---\ntitle: "Title"\n---\n\n# Title\n\nBody.\n'


def test_title_is_written_as_a_json_string(build: BuildProject) -> None:
    result = build(
        {"index.rst": 'The "quoted" title\n==================\n'},
        conf="smartquotes = False\n",
    )
    assert 'title: "The \\"quoted\\" title"\n' in result.mdx()


def test_description_comes_from_meta_with_whitespace_collapsed(
    build: BuildProject,
) -> None:
    result = build(
        {
            "index.rst": """\
            .. meta::
               :description: A   spaced
                  description

            Title
            =====
            """
        }
    )
    assert 'description: "A spaced description"\n' in result.mdx()


def test_document_without_title_omits_it_and_warns(build: BuildProject) -> None:
    result = build({"index.rst": "Just text.\n"})
    assert result.mdx() == "---\n---\n\nJust text.\n"
    assert "document has no title" in result.warnings
    assert "[quantum-docs.no_title]" in result.warnings


def test_other_meta_is_not_written_and_warns(build: BuildProject) -> None:
    result = build({"index.rst": ".. meta::\n   :keywords: a\n\nTitle\n=====\n"})
    assert "keywords" not in result.mdx()
    assert "meta keywords is not written" in result.warnings
    assert "[quantum-docs.unmapped]" in result.warnings


def test_warnings_can_be_suppressed_by_subtype(build: BuildProject) -> None:
    result = build(
        {"index.rst": "Just text.\n"},
        conf='suppress_warnings = ["quantum-docs.no_title"]\n',
    )
    assert result.warnings == ""
