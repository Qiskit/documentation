import re

from sphinx_build import BuildProject

CLASS_UNDER_SECTION = """\
Title
=====

Section
-------

.. py:class:: Foo(x)

   Class doc.

   .. py:method:: bar(y)

      Method doc.

   .. py:attribute:: baz
      :type: int

      Attribute doc.
"""


def headings(mdx: str) -> list[str]:
    return re.findall(r"^#+ .*$", mdx, flags=re.MULTILINE)


def test_python_objects_are_wrapped_in_api_object_with_their_id(
    build: BuildProject,
) -> None:
    mdx = build({"index.rst": CLASS_UNDER_SECTION}).mdx()
    assert '<ApiObject id="Foo">' in mdx
    assert '<ApiObject id="Foo.bar">' in mdx
    assert '<ApiObject id="Foo.baz">' in mdx


def test_members_are_nested_inside_their_class(build: BuildProject) -> None:
    mdx = build({"index.rst": CLASS_UNDER_SECTION}).mdx()
    order = [
        mdx.index('<ApiObject id="Foo">'),
        mdx.index('<ApiObject id="Foo.bar">'),
        mdx.index('<ApiObject id="Foo.baz">'),
        mdx.rindex("</ApiObject>"),
    ]
    assert order == sorted(order)
    assert mdx.count("<ApiObject ") == mdx.count("</ApiObject>") == 3


def test_every_python_object_kind_is_wrapped(build: BuildProject) -> None:
    mdx = build(
        {
            "index.rst": """\
            Title
            =====

            .. py:function:: func()

            .. py:data:: var

            .. py:class:: Klass

               .. py:method:: meth()

               .. py:property:: prop

               .. py:attribute:: attr
            """
        }
    ).mdx()
    ids = re.findall(r'<ApiObject id="([^"]*)">', mdx)
    assert ids == ["func", "var", "Klass", "Klass.meth", "Klass.prop", "Klass.attr"]


def test_objects_get_a_heading_one_level_below_their_context(
    build: BuildProject,
) -> None:
    mdx = build({"index.rst": CLASS_UNDER_SECTION}).mdx()
    assert headings(mdx) == ["# Title", "## Section", "### Foo", "#### bar", "#### baz"]


def test_heading_uses_the_short_name_of_a_member(build: BuildProject) -> None:
    mdx = build({"index.rst": CLASS_UNDER_SECTION}).mdx()
    assert "#### bar\n\n<ApiObject" in mdx
    assert "Foo.bar" not in "\n".join(headings(mdx))


DEEP_SECTIONS = """\
One
===

Two
---

Three
~~~~~

Four
^^^^

Five
\"\"\"\"

.. py:class:: Foo

   .. py:method:: bar()
"""


def test_heading_level_stops_at_six(build: BuildProject) -> None:
    mdx = build({"index.rst": DEEP_SECTIONS}).mdx()
    assert headings(mdx)[-2:] == ["###### Foo", "###### bar"]


def test_object_alone_on_its_page_has_no_heading(build: BuildProject) -> None:
    mdx = build({"index.rst": "Foo\n===\n\n.. py:class:: Foo\n\n   Doc.\n"}).mdx()
    assert headings(mdx) == ["# Foo"]
    assert '<ApiObject id="Foo">' in mdx


def test_members_of_a_page_level_object_start_at_level_two(
    build: BuildProject,
) -> None:
    mdx = build(
        {"index.rst": "Foo\n===\n\n.. py:class:: Foo\n\n   .. py:method:: bar()\n"}
    ).mdx()
    assert headings(mdx) == ["# Foo", "## bar"]


def test_no_heading_without_a_toc_entry(build: BuildProject) -> None:
    rst = "Title\n=====\n\nText.\n\n.. py:function:: f()\n"
    with_entries = build({"index.rst": rst}).mdx()
    without_entries = build(
        {"index.rst": rst}, conf="toc_object_entries = False\n"
    ).mdx()
    assert headings(with_entries) == ["# Title", "## f"]
    assert headings(without_entries) == ["# Title"]
    assert '<ApiObject id="f">' in without_entries


def test_no_contents_entry_option_removes_the_heading(build: BuildProject) -> None:
    rst = "Title\n=====\n\nText.\n\n.. py:function:: f()\n   :no-contents-entry:\n"
    mdx = build({"index.rst": rst}).mdx()
    assert headings(mdx) == ["# Title"]
    assert '<ApiObject id="f">' in mdx


def test_objects_from_other_domains_are_not_wrapped(build: BuildProject) -> None:
    mdx = build(
        {"index.rst": "Title\n=====\n\n.. js:function:: f(x)\n\n   Doc.\n"}
    ).mdx()
    assert "<ApiObject" not in mdx
    assert "<ApiSignature" not in mdx


def test_signature_is_the_first_child_of_its_object(build: BuildProject) -> None:
    mdx = build(
        {"index.rst": "Title\n=====\n\n.. py:function:: f(a, b)\n\n   Doc.\n"}
    ).mdx()
    assert mdx.endswith(
        '<ApiObject id="f">\n\n'
        '<ApiSignature><span className="sig-name descname">f</span>'
        '(<span className="n">a</span>, <span className="n">b</span>)</ApiSignature>\n\n'
        "Doc.\n\n</ApiObject>\n"
    )


def test_class_signature_has_a_property_span_for_its_keyword(
    build: BuildProject,
) -> None:
    mdx = build({"index.rst": "Title\n=====\n\n.. py:class:: Foo\n"}).mdx()
    assert re.search(
        r'<ApiSignature><span className="property">'
        r'(<span className="k">)?class(</span>)?</span> '
        r'<span className="sig-name descname">Foo</span></ApiSignature>',
        mdx,
    )


def test_member_signature_starts_with_the_class_name(build: BuildProject) -> None:
    mdx = build({"index.rst": CLASS_UNDER_SECTION}).mdx()
    assert (
        '<ApiSignature><span className="sig-prename descclassname">Foo.</span>'
        '<span className="sig-name descname">bar</span>(<span className="n">y</span>)'
        "</ApiSignature>"
    ) in mdx


def test_attribute_signature_has_its_type(build: BuildProject) -> None:
    mdx = build({"index.rst": CLASS_UNDER_SECTION}).mdx()
    assert (
        '<span className="sig-name descname">baz</span>'
        '<span className="property"><span className="p">:</span> int</span>'
    ) in mdx


def test_return_annotation_follows_an_arrow(build: BuildProject) -> None:
    mdx = build({"index.rst": "Title\n=====\n\n.. py:function:: f() -> int\n"}).mdx()
    assert '<span className="sig-name descname">f</span>() → int</ApiSignature>' in mdx


def test_optional_parameters_are_in_brackets(build: BuildProject) -> None:
    mdx = build({"index.rst": "Title\n=====\n\n.. py:function:: f(a[, b])\n"}).mdx()
    assert (
        '(<span className="n">a</span>[, <span className="n">b</span>])</ApiSignature>'
    ) in mdx


def test_each_signature_of_an_object_is_written(build: BuildProject) -> None:
    mdx = build(
        {"index.rst": "Title\n=====\n\n.. py:function:: f(a)\n              f(a, b)\n"}
    ).mdx()
    assert mdx.count("<ApiSignature") == 2


def test_long_signature_wraps_its_parameters(build: BuildProject) -> None:
    rst = "Title\n=====\n\n.. py:function:: f(first, second, third)\n"
    short = build({"index.rst": rst}).mdx()
    wrapped = build(
        {"index.rst": rst}, conf="maximum_signature_line_length = 10\n"
    ).mdx()
    assert "sig-params" not in short
    assert '<span className="sig-params">' in wrapped
    assert wrapped.count(",<br />") == 2


def test_source_prop_comes_from_linkcode_resolve(build: BuildProject) -> None:
    mdx = build(
        {"index.rst": "Title\n=====\n\n.. py:function:: f()\n"},
        extensions=["sphinx.ext.linkcode"],
        conf="""\
        def linkcode_resolve(domain, info):
            return "https://example.com/" + info["fullname"]
        """,
    ).mdx()
    assert '<ApiSignature source="https://example.com/f">' in mdx


def test_source_prop_is_escaped(build: BuildProject) -> None:
    mdx = build(
        {"index.rst": "Title\n=====\n\n.. py:function:: f()\n"},
        extensions=["sphinx.ext.linkcode"],
        conf="""\
        def linkcode_resolve(domain, info):
            return 'https://example.com/?a=1&b="2"'
        """,
    ).mdx()
    assert 'source="https://example.com/?a=1&amp;b=&quot;2&quot;"' in mdx


def test_source_prop_is_only_on_the_first_signature(build: BuildProject) -> None:
    mdx = build(
        {"index.rst": "Title\n=====\n\n.. py:function:: f(a)\n              f(a, b)\n"},
        extensions=["sphinx.ext.linkcode"],
        conf="""\
        def linkcode_resolve(domain, info):
            return "https://example.com/f"
        """,
    ).mdx()
    assert mdx.count("<ApiSignature source=") == 1
    assert mdx.count("<ApiSignature>") == 1


def test_no_source_prop_without_linkcode_resolve(build: BuildProject) -> None:
    mdx = build({"index.rst": "Title\n=====\n\n.. py:function:: f()\n"}).mdx()
    assert "source=" not in mdx


FIELDS = """\
Title
=====

.. py:function:: add(a, b)

   Add.

   :param int a: First.
   :param b: Second.
   :returns: The sum.
   :raises ValueError: Bad.
   :rtype: int
"""


def test_fields_are_written_as_api_fields(build: BuildProject) -> None:
    mdx = build({"index.rst": FIELDS}).mdx()
    assert mdx.endswith(
        """\
<ApiFields>

<dt>Parameters</dt>

<dd>

<ApiFieldItems>

* **a**: <em>int</em>

  First.
* **b**

  Second.

</ApiFieldItems>

</dd>

<dt>Returns</dt>

<dd>

The sum.

</dd>

<dt>Raises</dt>

<dd>

<ApiFieldItems>

* **ValueError**

  Bad.

</ApiFieldItems>

</dd>

<dt>Return type</dt>

<dd>

<ApiFieldItems>

* int

</ApiFieldItems>

</dd>

</ApiFields>

</ApiObject>
"""
    )


def test_field_list_that_is_not_a_known_field_is_plain(build: BuildProject) -> None:
    mdx = build(
        {
            "index.rst": "Title\n=====\n\n.. py:function:: f()\n\n   :custom: Some value.\n"
        }
    ).mdx()
    assert (
        "<ApiFields>\n\n<dt>Custom</dt>\n\n<dd>\n\nSome value.\n\n</dd>\n\n</ApiFields>"
    ) in mdx
    assert "<ApiFieldItems>" not in mdx
