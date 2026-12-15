# Output reference

This page describes what the `quantum-docs` builder writes: the files, the page layout, the links, and the MDX components that a consuming site must support.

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

The `page://` and `asset://` prefixes are not real URL schemes. The consuming site must replace them with its own page URLs and asset URLs. The anchors are Sphinx's ids, such as `demo.Counter` or a heading's slug.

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

## MDX components

The consuming site must define these components.

### `Admonition`

```mdx
<Admonition type="caution" title="Warning">

Be careful.

</Admonition>
```

`type` is one of `note`, `tip`, `caution` and `danger`. `title` is Sphinx's label for the directive, such as `Warning` or `See also`.

| Sphinx directive                  | `type`    |
| --------------------------------- | --------- |
| `note`, `seealso`                 | `note`    |
| `tip`, `hint`                     | `tip`     |
| `caution`, `warning`, `attention` | `caution` |
| `danger`, `error`, `important`    | `danger`  |

A generic `.. admonition:: Title` uses `type="note"` and your title. If the directive has a class from the table, such as `:class: warning`, it uses that class's type.

### `ApiObject`

Wraps one documented Python object: a class, function, method, property, attribute or variable. The `id` prop is the object's first Sphinx id, such as `demo.Counter.increment`.

```mdx
### Counter

<ApiObject id="demo.Counter">

…

#### increment

<ApiObject id="demo.Counter.increment">

…

</ApiObject>

</ApiObject>
```

- Members nest inside the `ApiObject` of their class.
- An object that has a table-of-contents entry gets a heading before its `<ApiObject>`. The heading shows the object's short name, such as `increment`. Its level is one deeper than the enclosing section or object, up to level 6.
- An object that is the only content of a page's top-level section gets no heading, because the page title already names it.
- Objects from other Sphinx domains are not wrapped.

### `ApiSignature`

The signature of an object, always the first child of its `<ApiObject>`.

```mdx
<ApiSignature source="https://…">
  <span className="property">class</span>{" "}
  <span className="sig-prename descclassname">demo.</span>
  <span className="sig-name descname">Counter</span>(
  <span className="n">start</span>
  <span className="o">=</span>
  <span className="default_value">0</span>)
</ApiSignature>
```

- Each `<span>` has the Sphinx classes of its node as `className`, such as `sig-name descname`, `n` or `default_value`. Annotations such as `class` and `property` use `property`.
- Parameters are inside parentheses and separated by `, `.
- If the signature is longer than `python_maximum_signature_line_length` (or `maximum_signature_line_length`), the parameters are wrapped in `<span className="sig-params">`. They are separated by `,<br />`.
- A return annotation appears as ` → <type>`.
- Method, property and attribute signatures start with the class name, such as `Counter.increment`.
- The `source` prop is the URL that your `linkcode_resolve` returns for the object. It appears only on the first signature of an object, and only when `linkcode_resolve` is set.

### `ApiFields` and `ApiFieldItems`

Sphinx field lists, such as `Parameters`, `Returns`, `Raises` and `Return type`, become a `<dl>`-like structure:

```mdx
<ApiFields>

<dt>Parameters</dt>

<dd>

<ApiFieldItems>

- **a**: <em>int</em>

  First number.

- **b**: <em>int</em>

  Second number.

</ApiFieldItems>

</dd>

<dt>Returns</dt>

<dd>

The sum.

</dd>

</ApiFields>
```

- Each field is a `<dt>` with the field name, then a `<dd>` with its body.
- `<ApiFieldItems>` wraps a bullet list when the field is a Sphinx list field (`Parameters`, `Raises`, and so on) or `Return type`. Each bullet starts with the item name in bold, then `: ` and the type, then the description as an indented block.
- A field whose body does not fit this pattern, such as `Returns` above, has plain content in its `<dd>`. The builder does not guess at structure it cannot read from the node tree.

### `ApiSectionLabel`

A rubric without a heading level. It renders as a small label instead of a heading:

```mdx
<ApiSectionLabel>A rubric</ApiSectionLabel>
```

### `DefinitionTooltip`

An abbreviation with an explanation:

```mdx
<DefinitionTooltip definition="Quantum Processing Unit">QPU</DefinitionTooltip>
```

### `NotebookOutput`

For pages built from notebooks with [nbsphinx](https://nbsphinx.readthedocs.io). The builder writes:

- Each input cell as a fenced code block with the notebook's language.
- Each cell's outputs together in one `<NotebookOutput>`. A cell with no outputs has none.
- Text outputs, such as printed text, results and tracebacks, as fenced code blocks with no language.
- Image outputs as images, with the files in `_images/`.
- A warning, `quantum-docs.unmapped`, for HTML output and for any output with no text form. The builder does not write that output.

## HTML tags

The builder also writes plain HTML tags: `<em>`, `<dl>`, `<dt>`, `<dd>`, `<span className="…">`, `<abbr>`, `<a id="…"></a>` for labels, and `<br />` inside wrapped signatures. They use `className`, not `class`, because MDX is JSX.

## Table of contents

A `toctree` directive writes a list in the page body: a heading with the caption, then a nested bullet list of links to each page and its headings or objects. All links use `page://`.

The same information is in `manifest.json`, which the site can use to build navigation.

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
