import pytest
from sphinx_build import BuildProject


def body(build: BuildProject, rst: str, conf: str = "") -> str:
    """Build a one-page project and return the page without its frontmatter."""
    result = build({"index.rst": f"Title\n=====\n\n{rst}"}, conf=conf)
    return result.mdx().split("# Title\n\n", 1)[1]


def test_emphasis_is_written_as_em_tags(build: BuildProject) -> None:
    assert body(build, "*soft* and **strong**.\n") == "<em>soft</em> and **strong**.\n"


def test_angle_bracket_and_brace_in_text_are_escaped(build: BuildProject) -> None:
    assert body(build, "A <b> and {x}.\n") == "A \\<b> and \\{x}.\n"


def test_angle_bracket_and_brace_in_code_blocks_are_not_escaped(
    build: BuildProject,
) -> None:
    assert body(build, "::\n\n   <b>{x}\n") == "```python\n<b>{x}\n```\n"


@pytest.mark.parametrize(
    ("language", "fence"),
    [
        ("python", "python"),
        ("python3", "python"),
        ("py3", "python"),
        ("pycon", "python"),
        ("default", "python"),
        ("none", "text"),
        ("bash", "bash"),
    ],
)
def test_code_block_language(build: BuildProject, language: str, fence: str) -> None:
    rst = f".. code-block:: {language}\n\n   code\n"
    assert body(build, rst) == f"```{fence}\ncode\n```\n"


def test_doctest_block_is_a_python_code_block(build: BuildProject) -> None:
    assert body(build, ">>> 1 + 1\n2\n") == "```python\n>>> 1 + 1\n2\n```\n"


def test_block_quote_keeps_its_marker_on_blank_lines(build: BuildProject) -> None:
    lines = body(build, "    one\n\n    two\n").splitlines()
    assert [line.rstrip() for line in lines if line] == ["> one", ">", "> two"]


def test_table_with_header(build: BuildProject) -> None:
    rst = ".. list-table::\n   :header-rows: 1\n\n   * - Name\n     - Value\n   * - a\n     - 1\n"
    lines = body(build, rst).splitlines()
    assert lines[0].replace(" ", "") == "|Name|Value|"
    assert lines[2].replace(" ", "") == "|a|1|"


def test_table_without_header_gets_an_empty_header_row(build: BuildProject) -> None:
    lines = body(build, ".. list-table::\n\n   * - a\n     - b\n").splitlines()
    assert lines[0].replace(" ", "") == "|||"
    assert lines[2].replace(" ", "") == "|a|b|"


def test_glossary_term_keeps_its_id_on_the_dt(build: BuildProject) -> None:
    out = body(build, ".. glossary::\n\n   term\n      Defined.\n")
    assert out == (
        '<dl>\n\n<dt id="term-term">term</dt>\n\n<dd>\n\nDefined.\n\n</dd>\n\n</dl>\n'
    )


def test_definition_list_is_a_dl(build: BuildProject) -> None:
    out = body(build, "term\n   Defined.\n")
    assert out == "<dl>\n\n<dt>term</dt>\n\n<dd>\n\nDefined.\n\n</dd>\n\n</dl>\n"


def test_abbreviation_with_explanation_is_a_tooltip(build: BuildProject) -> None:
    out = body(build, ":abbr:`QPU (Quantum Processing Unit)`\n")
    assert out == (
        '<DefinitionTooltip definition="Quantum Processing Unit">QPU</DefinitionTooltip>\n'
    )


def test_abbreviation_without_explanation_is_abbr(build: BuildProject) -> None:
    assert body(build, ":abbr:`QPU`\n") == "<abbr>QPU</abbr>\n"


def test_rubric_is_a_section_label(build: BuildProject) -> None:
    out = body(build, ".. rubric:: Attributes\n")
    assert out == "<ApiSectionLabel>Attributes</ApiSectionLabel>\n"


def test_versionadded_is_a_plain_paragraph(build: BuildProject) -> None:
    out = body(build, ".. versionadded:: 1.0\n   Added a thing.\n")
    assert out == "Added in version 1.0: Added a thing.\n"


def test_inline_and_block_math(build: BuildProject) -> None:
    out = body(
        build,
        "Inline :math:`x^2` here.\n\n.. math::\n\n   E = mc^2\n",
        conf='extensions.append("sphinx.ext.mathjax")\n',
    )
    assert "Inline $x^2$ here." in out
    assert "$$\nE = mc^2\n$$" in out


def test_comment_is_not_written(build: BuildProject) -> None:
    assert body(build, ".. a comment\n\nafter\n") == "after\n"


def test_raw_content_is_not_written_and_warns(build: BuildProject) -> None:
    result = build(
        {"index.rst": "Title\n=====\n\n.. raw:: html\n\n   <b>x</b>\n\nafter\n"}
    )
    assert "<b>" not in result.mdx()
    assert "raw html content is not written" in result.warnings
    assert "[quantum-docs.unmapped]" in result.warnings
