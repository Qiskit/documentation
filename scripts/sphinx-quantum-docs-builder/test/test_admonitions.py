import pytest
from sphinx_build import BuildProject


def admonition(build: BuildProject, rst: str) -> str:
    result = build({"index.rst": f"Title\n=====\n\n{rst}"})
    return result.mdx().split("# Title\n\n", 1)[1]


@pytest.mark.parametrize(
    ("directive", "kind", "title"),
    [
        ("note", "note", "Note"),
        ("seealso", "note", "See also"),
        ("tip", "tip", "Tip"),
        ("hint", "tip", "Hint"),
        ("caution", "caution", "Caution"),
        ("warning", "caution", "Warning"),
        ("attention", "caution", "Attention"),
        ("danger", "danger", "Danger"),
        ("error", "danger", "Error"),
        ("important", "danger", "Important"),
    ],
)
def test_admonition_directive(
    build: BuildProject, directive: str, kind: str, title: str
) -> None:
    out = admonition(build, f".. {directive}::\n   Body text.\n")
    assert out == (
        f'<Admonition type="{kind}" title="{title}">\n\nBody text.\n\n</Admonition>\n'
    )


def test_generic_admonition_is_a_note_with_its_own_title(build: BuildProject) -> None:
    out = admonition(build, ".. admonition:: Custom title\n\n   Body text.\n")
    assert out == (
        '<Admonition type="note" title="Custom title">\n\nBody text.\n\n</Admonition>\n'
    )


def test_generic_admonition_takes_its_type_from_a_known_class(
    build: BuildProject,
) -> None:
    rst = ".. admonition:: Careful\n   :class: danger\n\n   Body text.\n"
    assert admonition(build, rst).startswith(
        '<Admonition type="danger" title="Careful">'
    )


def test_admonition_content_can_have_several_blocks(build: BuildProject) -> None:
    out = admonition(build, ".. note::\n\n   One.\n\n   * item\n")
    assert out == (
        '<Admonition type="note" title="Note">\n\nOne.\n\n* item\n\n</Admonition>\n'
    )
