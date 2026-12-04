import re

from sphinx_markdown_builder.escape import escape_markdown_chars

PAGE_SCHEME = "page://"
ASSET_SCHEME = "asset://"
IMAGE_DIR = "_images"


def escape_mdx_chars(text: str) -> str:
    return re.compile(r"([<{])").sub(r"\\\1", escape_markdown_chars(text))


def jsx_props(props: dict[str, str | bool | None]) -> str:
    parts = []
    for key, value in props.items():
        if value is True:
            parts.append(f"{key}={{true}}")
        elif isinstance(value, str) and value:
            escaped = value.replace("&", "&amp;").replace('"', "&quot;")
            parts.append(f'{key}="{escaped}"')
    return " ".join(parts)


def code_fence(text: str, language: str = "") -> str:
    return f"```{language}\n{text.rstrip()}\n```"


def page_uri(docname: str) -> str:
    return PAGE_SCHEME + docname


def image_uri(name: str) -> str:
    return f"{ASSET_SCHEME}{IMAGE_DIR}/{name}"
