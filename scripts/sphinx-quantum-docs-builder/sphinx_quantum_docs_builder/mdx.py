import re
from urllib.parse import quote

from sphinx_markdown_builder.escape import escape_markdown_chars

PAGE_SCHEME = "page://"
ASSET_SCHEME = "asset://"
IMAGE_DIR = "_images"


def escape_mdx_chars(text: str) -> str:
    return re.sub(r"([<{])", r"\\\1", escape_markdown_chars(text))


def escape_alt(text: str) -> str:
    return re.sub(r"([\[\]])", r"\\\1", escape_mdx_chars(text))


def jsx_props(props: dict[str, str | bool | None]) -> str:
    parts = []
    for key, value in props.items():
        if value is True:
            parts.append(f"{key}={{true}}")
        elif isinstance(value, str) and value:
            escaped = value.replace("&", "&amp;").replace('"', "&quot;")
            parts.append(f'{key}="{escaped}"')
    return " ".join(parts)


def open_tag(name: str, props: dict[str, str | bool | None] | None = None) -> str:
    rendered = jsx_props(props or {})
    return f"<{name} {rendered}>" if rendered else f"<{name}>"


def code_language(language: str) -> str:
    aliases = {
        "default": "python",
        "python3": "python",
        "py3": "python",
        "pycon": "python",
        "ipython": "python",
        "ipython3": "python",
        "none": "text",
    }
    return aliases.get(language, language)


def fence_for(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    return "`" * max(3, longest + 1)


def code_fence(text: str, language: str = "") -> str:
    fence = fence_for(text)
    return f"{fence}{language}\n{text.rstrip()}\n{fence}"


def link_uri(uri: str) -> str:
    return quote(uri, safe=":/?#[]@!$&'*+,;=%~")


def page_uri(docname: str) -> str:
    return PAGE_SCHEME + docname


def image_uri(name: str) -> str:
    return f"{ASSET_SCHEME}{IMAGE_DIR}/{name}"
