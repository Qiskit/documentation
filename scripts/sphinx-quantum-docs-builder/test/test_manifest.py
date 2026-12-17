from sphinx_build import BuildProject


def test_release_comes_from_conf(build: BuildProject) -> None:
    result = build({"index.rst": "Title\n=====\n"}, conf='release = "1.2.3"\n')
    assert result.manifest()["release"] == "1.2.3"


def test_pages_are_sorted_by_docname_with_titles(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. toctree::\n\n   zebra\n   alpha\n",
            "zebra.rst": "Zebra\n=====\n",
            "alpha.rst": "Alpha\n=====\n",
        }
    )
    pages = result.manifest()["pages"]
    assert list(pages) == ["alpha", "index", "zebra"]
    assert pages["alpha"] == {"title": "Alpha"}


def test_page_without_title_has_no_title_key(build: BuildProject) -> None:
    result = build({"index.rst": "Just text.\n"})
    assert result.manifest()["pages"]["index"] == {}


def test_toctree_entries(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": """\
            Home
            ====

            .. toctree::
               :caption: Contents

               guide
               Custom title <sub/page>
               Python <https://python.org>
               self
            """,
            "guide.rst": "Guide\n=====\n",
            "sub/page.rst": "Page\n====\n",
        }
    )
    assert result.manifest()["pages"]["index"]["toctrees"] == [
        {
            "caption": "Contents",
            "entries": [
                {"page": "guide"},
                {"page": "sub/page", "title": "Custom title"},
                {"url": "https://python.org", "title": "Python"},
                {"page": "index"},
            ],
        }
    ]


def test_toctree_without_caption_has_null_caption(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. toctree::\n\n   guide\n",
            "guide.rst": "Guide\n=====\n",
        }
    )
    assert result.manifest()["pages"]["index"]["toctrees"][0]["caption"] is None


def test_each_toctree_on_a_page_is_listed_in_order(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": """\
            Home
            ====

            .. toctree::
               :caption: First

               one

            .. toctree::
               :caption: Second

               two
            """,
            "one.rst": "One\n===\n",
            "two.rst": "Two\n===\n",
        }
    )
    toctrees = result.manifest()["pages"]["index"]["toctrees"]
    assert [tree["caption"] for tree in toctrees] == ["First", "Second"]


def test_hidden_toctree_is_in_the_manifest_but_not_the_page(
    build: BuildProject,
) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. toctree::\n   :hidden:\n\n   guide\n",
            "guide.rst": "Guide\n=====\n",
        }
    )
    assert result.manifest()["pages"]["index"]["toctrees"][0]["entries"] == [
        {"page": "guide"}
    ]
    assert "page://guide" not in result.mdx()


def test_visible_toctree_is_written_in_the_page_as_a_list(
    build: BuildProject,
) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. toctree::\n   :caption: Contents\n\n   guide\n",
            "guide.rst": "Guide\n=====\n",
        }
    )
    assert "# Contents\n\n* [Guide](page://guide)\n" in result.mdx()
