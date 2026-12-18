import json
import shutil

import pytest
from sphinx_build import BuildProject

pytest.importorskip("nbsphinx")

PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6k"
    "gAAAABJRU5ErkJggg=="
)


def notebook(*cells: dict) -> str:
    return json.dumps(
        {
            "cells": list(cells),
            "metadata": {
                "kernelspec": {
                    "name": "python3",
                    "display_name": "Python 3",
                    "language": "python",
                },
                "language_info": {"name": "python"},
            },
            "nbformat": 4,
            "nbformat_minor": 5,
        }
    )


def code(source: str, *outputs: dict, cell_id: str = "c1") -> dict:
    return {
        "cell_type": "code",
        "id": cell_id,
        "execution_count": 1,
        "metadata": {},
        "source": source,
        "outputs": list(outputs),
    }


def stream(text: str) -> dict:
    return {"output_type": "stream", "name": "stdout", "text": text}


def build_notebook(build: BuildProject, *cells: dict):
    return build(
        {
            "index.rst": "Home\n====\n\n.. toctree::\n\n   nb\n",
            "nb.ipynb": notebook(*cells),
        },
        extensions=["nbsphinx"],
        conf='nbsphinx_execute = "never"\n',
    )


def test_code_cell_is_a_python_code_block(build: BuildProject) -> None:
    mdx = build_notebook(build, code("x = 1")).mdx("nb")
    assert "```python\nx = 1\n```\n" in mdx
    assert "<NotebookOutput>" not in mdx


def test_text_outputs_are_code_blocks_in_one_notebook_output(
    build: BuildProject,
) -> None:
    result = {
        "output_type": "execute_result",
        "execution_count": 1,
        "metadata": {},
        "data": {"text/plain": "2"},
    }
    mdx = build_notebook(build, code("print('hi')\n1 + 1", stream("hi\n"), result)).mdx(
        "nb"
    )
    assert (
        "```python\nprint('hi')\n1 + 1\n```\n\n"
        "<NotebookOutput>\n\n```\nhi\n```\n\n```\n2\n```\n\n</NotebookOutput>\n"
    ) in mdx


def test_each_cell_with_output_gets_its_own_notebook_output(
    build: BuildProject,
) -> None:
    mdx = build_notebook(
        build,
        code("a", stream("one\n"), cell_id="c1"),
        code("b", stream("two\n"), cell_id="c2"),
    ).mdx("nb")
    assert mdx.count("<NotebookOutput>") == mdx.count("</NotebookOutput>") == 2


def test_error_output_is_its_traceback(build: BuildProject) -> None:
    error = {
        "output_type": "error",
        "ename": "ZeroDivisionError",
        "evalue": "division by zero",
        "traceback": ["ZeroDivisionError: division by zero"],
    }
    mdx = build_notebook(build, code("1/0", error)).mdx("nb")
    assert "<NotebookOutput>\n\n```\nZeroDivisionError: division by zero\n```" in mdx


def test_image_output_is_an_image_and_is_copied(build: BuildProject) -> None:
    image = {
        "output_type": "display_data",
        "metadata": {},
        "data": {"image/png": PNG, "text/plain": "<Figure>"},
    }
    result = build_notebook(build, code("plot", image))
    assert "![image](asset://_images/nb_0_0.png)" in result.mdx("nb")
    assert "_images/nb_0_0.png" in result.files()


def test_output_with_only_html_warns(build: BuildProject) -> None:
    html = {
        "output_type": "display_data",
        "metadata": {},
        "data": {"text/html": "<b>bold</b>"},
    }
    result = build_notebook(build, code("html", html))
    assert "<b>" not in result.mdx("nb")
    assert "[quantum-docs.unmapped]" in result.warnings


@pytest.mark.skipif(shutil.which("pandoc") is None, reason="nbsphinx needs pandoc")
def test_markdown_cell_is_prose_and_gives_the_page_title(build: BuildProject) -> None:
    markdown = {
        "cell_type": "markdown",
        "id": "m1",
        "metadata": {},
        "source": "# Notebook title\n\nSome *markdown*.",
    }
    mdx = build_notebook(build, markdown, code("x = 1")).mdx("nb")
    assert mdx.startswith('---\ntitle: "Notebook title"\n---\n\n# Notebook title\n')
    assert "Some <em>markdown</em>." in mdx
