# Output reference

This page describes what the `quantum-docs` builder writes: the files, the page layout, and the links.

The builder reads Sphinx's document tree. It does not parse text or HTML, so every output below comes from a specific kind of Sphinx node.

## Files

For a build into `<output dir>`, the builder writes:

| Path                                | Content                                                                           |
| ----------------------------------- | --------------------------------------------------------------------------------- |
| `<output dir>/<docname>.mdx`        | One page for each Sphinx document. The path is the document's docname, unchanged. |
| `<output dir>/manifest.json`        | Each page's title and toctrees. See [manifest.json](#manifestjson).               |
| `<output dir>/_images/<image name>` | A copy of each image that the pages use. Sphinx chooses the file names.           |

The builder does not rename docnames or change anchor ids. A page keeps the path and the ids that Sphinx gives it.

## Page layout

Each page starts with YAML frontmatter, then a blank line, then the body.

```mdx
---
title: "Demo"
description: "A demo package for the builder."
---

# Demo
```

- `title` is the document's title, taken from its first title. If the document has no title, the builder omits `title` and emits the `quantum-docs.no_title` warning.
- `description` comes from a `.. meta::` directive with `:description:`. The builder omits it when there is none. Other `.. meta::` fields are not written, and they emit the `quantum-docs.unmapped` warning.
- Values are written as JSON strings, so quotes and special characters are escaped.

The body starts with the document's title as a level 1 heading.

## Links and images

| Link target                                  | Output                                             |
| -------------------------------------------- | -------------------------------------------------- |
| Another document, such as `:doc:` or `:ref:` | `page://<docname>`, or `page://<docname>#<anchor>` |
| An object or anchor on the same page         | `#<anchor>`                                        |
| An external URL                              | The URL, unchanged                                 |
| An image                                     | `asset://_images/<image name>`                     |

The `page://` and `asset://` prefixes are not real URL schemes. They mark a link to a page and a link to an image. The anchors are Sphinx's ids, such as `demo.Counter` or a heading's slug.

A Sphinx label, such as `.. _guide-label:`, becomes an `<a id="guide-label"></a>` line before the content it labels. A `:ref:` to that label links to `page://<docname>#guide-label`.

## Standard Markdown

The builder uses [sphinx-markdown-builder](https://github.com/liran-funaro/sphinx-markdown-builder) for most prose, with these results:

| Sphinx content                                 | Output                                                                                 |
| ---------------------------------------------- | -------------------------------------------------------------------------------------- |
| Paragraphs, lists, bold, inline code, links    | Standard Markdown                                                                      |
| Emphasis                                       | `<em>…</em>`, to avoid stray spaces that `*…*` can add                                 |
| Tables                                         | Pipe tables. A table without a header gets an empty header row.                        |
| Code blocks                                    | Fenced code blocks with a language                                                     |
| Doctest blocks                                 | A fenced `python` block                                                                |
| Inline math and math blocks                    | `$…$` and `$$ … $$`                                                                    |
| Block quotes                                   | `>` quotes. Blank lines inside the quote keep the `>`.                                 |
| Definition lists                               | `<dl>`, `<dt>` and `<dd>`. A term with an id gets that id on its `<dt>`.               |
| Rubrics                                        | A heading when the rubric has a `heading-level`. Otherwise `<ApiSectionLabel>`.        |
| Abbreviations                                  | `<DefinitionTooltip definition="…">` when there is an explanation. Otherwise `<abbr>`. |
| `versionadded`, `versionchanged`, `deprecated` | A plain paragraph, such as `Added in version 1.0: Added a thing.`                      |
| Comments                                       | Not written                                                                            |
| `raw` content                                  | Not written. The builder emits the `quantum-docs.unmapped` warning.                    |

The builder escapes `<` and `{` in text with a backslash, because MDX would read them as JSX. Code blocks are not escaped.

Code block languages `default`, `python3`, `py3`, `pycon`, `ipython` and `ipython3` become `python`. The language `none` becomes `text`.

## HTML tags

The builder also writes plain HTML tags: `<em>`, `<dl>`, `<dt>`, `<dd>`, `<span className="…">`, `<abbr>`, `<a id="…"></a>` for labels, and `<br />` inside wrapped signatures. They use `className`, not `class`, because MDX is JSX.

## Table of contents

A `toctree` directive writes a list in the page body: a heading with the caption, then a nested bullet list of links to each page and its headings or objects. All links use `page://`.

The same information is in `manifest.json`.

## manifest.json

```json
{
  "release": "1.2.3",
  "pages": {
    "guide": { "title": "Guide" },
    "index": {
      "title": "Demo",
      "toctrees": [
        {
          "caption": "Contents",
          "entries": [{ "page": "guide" }, { "page": "api" }]
        }
      ]
    }
  }
}
```

- `release` is the `release` value from `conf.py`.
- `pages` has one entry for each document, in alphabetical order of docname.
- `title` is the page title. It is omitted when the page has none.
- `toctrees` lists each `toctree` directive on the page, in order. It is omitted when the page has none.
- `caption` is the toctree caption, or `null` when there is none.
- Each entry has `page` (a docname) for an internal document, or `url` for an external link. It has a `title` only when the toctree entry sets its own title.
