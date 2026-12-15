from sphinx_build import BuildProject

GUIDE = """\
.. _guide-label:

Guide
=====

Text.

Subsection
----------

.. _deep-label:

Deep
~~~~

Deep text.
"""


def test_doc_link_uses_page_scheme(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\nSee :doc:`guide`.\n\n.. toctree::\n   :hidden:\n\n   guide\n",
            "guide.rst": GUIDE,
        }
    )
    assert "See [Guide](page://guide)." in result.mdx()


def test_ref_to_a_label_links_to_its_anchor_on_the_other_page(
    build: BuildProject,
) -> None:
    result = build(
        {
            "index.rst": """\
            Home
            ====

            See :ref:`the guide <guide-label>` and :ref:`deep <deep-label>`.

            .. toctree::
               :hidden:

               guide
            """,
            "guide.rst": GUIDE,
        }
    )
    assert (
        "See [the guide](page://guide#guide-label) and [deep](page://guide#deep-label)."
        in result.mdx()
    )


def test_label_is_written_as_an_anchor_before_its_heading(
    build: BuildProject,
) -> None:
    result = build({"index.rst": GUIDE})
    assert '<a id="guide-label"></a>\n\n# Guide\n' in result.mdx()
    assert '<a id="deep-label"></a>\n\n### Deep\n' in result.mdx()


def test_ref_on_the_same_page_is_a_bare_anchor(build: BuildProject) -> None:
    result = build(
        {"index.rst": ".. _here:\n\nHome\n====\n\nBack to :ref:`here <here>`.\n"}
    )
    assert "Back to [here](#here)." in result.mdx()


def test_external_link_is_unchanged(build: BuildProject) -> None:
    result = build(
        {"index.rst": "Home\n====\n\nA `link <https://example.com/a?b=1>`_.\n"}
    )
    assert "A [link](https://example.com/a?b=1)." in result.mdx()


def test_toctree_links_use_page_scheme_and_keep_docname_path(
    build: BuildProject,
) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. toctree::\n\n   sub/page\n",
            "sub/page.rst": "Page\n====\n",
        }
    )
    assert "* [Page](page://sub/page)" in result.mdx()


def test_image_uses_asset_scheme_and_is_copied(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. image:: logo.svg\n   :alt: A logo\n",
            "logo.svg": '<svg xmlns="http://www.w3.org/2000/svg"/>',
        }
    )
    assert "![A logo](asset://_images/logo.svg)" in result.mdx()
    assert "_images/logo.svg" in result.files()


def test_image_without_alt_text_gets_a_default(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. image:: logo.svg\n",
            "logo.svg": '<svg xmlns="http://www.w3.org/2000/svg"/>',
        }
    )
    assert "![image](asset://_images/logo.svg)" in result.mdx()


def test_remote_image_is_not_rewritten_or_copied(build: BuildProject) -> None:
    result = build(
        {
            "index.rst": "Home\n====\n\n.. image:: https://example.com/a.png\n   :alt: Remote\n"
        }
    )
    assert "![Remote](https://example.com/a.png)" in result.mdx()
    assert not any(name.startswith("_images") for name in result.files())
