from sphinx_build import BuildProject

TYPEHINTS_ORDER = "sphinx_quantum_docs_builder.typehints_order"

FILES = {
    "mod.py": '''\
        class Foo:
            """Class doc.

            .. rubric:: Attributes
            """

            def __init__(self, x: int):
                pass
        ''',
    "index.rst": "Title\n=====\n\n.. autoclass:: mod.Foo\n",
}
CONF = 'extensions.append("sphinx.ext.autodoc")\nautodoc_typehints = "description"\n'


def test_parameters_follow_the_rubric_without_the_extension(
    build: BuildProject,
) -> None:
    mdx = build(FILES, conf=CONF).mdx()
    assert mdx.index("Attributes") < mdx.index("Parameters")


def test_parameters_move_before_the_rubric_with_the_extension(
    build: BuildProject,
) -> None:
    mdx = build(FILES, conf=CONF, extensions=[TYPEHINTS_ORDER]).mdx()
    assert mdx.index("Parameters") < mdx.index("Attributes")


def test_parameters_written_in_the_docstring_are_not_moved(
    build: BuildProject,
) -> None:
    files = {
        "mod.py": '''\
            class Foo:
                """Class doc.

                .. rubric:: Attributes

                :param x: Documented.
                """

                def __init__(self, x: int):
                    pass
            ''',
        "index.rst": "Title\n=====\n\n.. autoclass:: mod.Foo\n",
    }
    mdx = build(files, conf=CONF, extensions=[TYPEHINTS_ORDER]).mdx()
    assert mdx.index("Attributes") < mdx.index("Parameters")
    assert mdx.count("Parameters") == 1
