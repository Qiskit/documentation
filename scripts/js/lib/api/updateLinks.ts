// This code is a Qiskit project.
//
// (C) Copyright IBM 2023.
//
// This code is licensed under the Apache License, Version 2.0. You may
// obtain a copy of this license in the LICENSE file in the root directory
// of this source tree or at http://www.apache.org/licenses/LICENSE-2.0.
//
// Any modifications or derivative works of this code must retain this
// copyright notice, and modified files need to carry a notice indicating
// that they have been altered from the originals.

import path from "node:path";
import { initial, keyBy, keys, last } from "lodash-es";
import type { Root } from "mdast";
import { visit } from "unist-util-visit";
import isAbsoluteUrl from "is-absolute-url";
import { unified } from "unified";
import remarkParse from "remark-parse";
import remarkMath from "remark-math";
import remarkGfm from "remark-gfm";
import remarkMdx from "remark-mdx";
import remarkStringify from "remark-stringify";

import {
  getLastPartFromFullIdentifier,
  removePart,
  removePrefix,
  removeSuffix,
} from "../stringUtils.js";
import type { HtmlToMdResultWithUrl } from "./HtmlToMdResult.js";
import { remarkStringifyOptions } from "./commonParserConfig.js";
import { ObjectsInv } from "./objectsInv.js";
import { Pkg } from "./Pkg.js";
import { transformSpecialCaseUrl } from "./specialCaseResults.js";
import { kebabCaseAndShortenPage } from "./normalizeResultUrls.js";
import {
  DOCS_BASE_PATH,
  C_API_BASE_PATH,
  PYTHON_API_FOLDERS,
} from "./paths.js";

export interface Link {
  url: string; // Where the link goes
  text?: string; // What the user sees
}

/**
 * Anchors generated from markdown headings are always lower case but, if these
 * headings are API references, Sphinx sometimes expects them to include
 * uppercase characters.
 *
 * As a heuristic, we assume urls containing periods are anchors to HTML id
 * tags (which preserve Sphinx's original casing), and anchors with no periods
 * are from markdown headings (which must be lower-cased). This seems to work
 * ok.
 */
function lowerCaseIfMarkdownAnchor(url: string): string {
  if (!url.includes("#")) {
    return url;
  }
  const [base, anchor] = url.split("#");
  return `${base}#${normalizeSphinxAnchor(anchor)}`;
}

export function normalizeSphinxAnchor(anchor: string): string {
  return anchor.includes(".") ? anchor : anchor.toLowerCase();
}

function hasDefinitionAncestor(node: any): boolean {
  let current = node.parent;

  while (current) {
    if (current.type === "definition") {
      return true;
    }
    current = current.parent;
  }

  return false;
}

export function normalizeUrl(
  url: string,
  resultsByName: { [key: string]: HtmlToMdResultWithUrl },
  itemNames: Set<string>,
  kwargs: {
    kebabCaseAndShorten: boolean;
    pkgName: string;
    pkgOutputDir: string;
  },
): string {
  if (isAbsoluteUrl(url)) return url;

  // We add the base path to the internal links if needed
  if (
    url.startsWith("/") &&
    !url.startsWith(DOCS_BASE_PATH) &&
    !url.endsWith(DOCS_BASE_PATH)
  ) {
    url = `${DOCS_BASE_PATH}${url}`;
  }

  // Absolute URLs are already normalized, except those pointing to the same API docs.
  // For those cases, we need to transform them to kebab-case.
  // Todo: Transform URLs pointing to other APIs, when they all use kebab-case.
  if (
    url.startsWith("/") &&
    !url.startsWith(`${DOCS_BASE_PATH}/api/${kwargs.pkgName}`)
  )
    return url;
  url = transformSpecialCaseUrl(url);

  // The C API uses the same artifact as the Python API, but all its pages are
  // located under the `cdoc` folder.
  const addQiskitPrefix =
    kwargs.pkgName == "qiskit-c" &&
    PYTHON_API_FOLDERS.some((f) => url.split("/").includes(f));

  url = removePart(url, "/", [...PYTHON_API_FOLDERS, ".."]);

  // Some packages link to the C API via relative `cdoc/` paths
  // (e.g. `../cdoc/qk-circuit.html#c.qk_circuit_new` in the Sphinx artifact, which
  // becomes `cdoc/qk-circuit.html#...` after the `..` is stripped above).
  // Rewrite these to absolute paths pointing to the qiskit-c package.
  if (url.startsWith(`${C_API_BASE_PATH}/`)) {
    const [pageWithHtml, hash] = removePrefix(url, `${C_API_BASE_PATH}/`).split(
      "#",
    );
    const page = removeSuffix(pageWithHtml, ".html");
    // The C API anchors are generated with getLastPartFromFullIdentifier (the last
    // dot-separated segment), so the Sphinx C domain hash must be reduced the same way:
    //   `c.qk_circuit_new`                  → `qk_circuit_new`   (strip the `c.` domain prefix)
    //   `c.QfExitCode.QfExitCode_ValueError` → `QfExitCode_ValueError`  (drop the enum scope too)
    const normalizedHash = hash
      ? getLastPartFromFullIdentifier(hash)
      : undefined;
    const pageAndHash = normalizedHash ? `${page}#${normalizedHash}` : page;
    // The C API package is always named `{pkgName}-c` (`qiskit` → `qiskit-c`,
    // `qiskit-fermions` → `qiskit-fermions-c`).  Replace the package-name segment rather
    // than substituting the literal `qiskit`: a plain `.replace("qiskit", "qiskit-c")`
    // rewrites the *first* match, turning `qiskit-fermions` into `qiskit-c-fermions`.
    // Replacing `pkgName` also preserves any version subdirectory (e.g. `.../qiskit/dev`).
    const cApiOutputDir = kwargs.pkgOutputDir.replace(
      kwargs.pkgName,
      `${kwargs.pkgName}-c`,
    );
    return `${cApiOutputDir}/${pageAndHash}`;
  }

  // TODO (#3375): Investigate if we can make this case more generic.
  // The Qiskit C API sometimes links to the Python API. In those cases, we need to add the
  // full prefix
  if (addQiskitPrefix) {
    return `${kwargs.pkgOutputDir.replace(kwargs.pkgName, "qiskit")}/${url}`;
  }

  const urlParts = url.split("/");
  const initialUrlParts = initial(urlParts);
  const [page, hash] = last(urlParts)!.split("#") as [
    string,
    string | undefined,
  ];

  const normalizedPage = kwargs.kebabCaseAndShorten
    ? kebabCaseAndShortenPage(page, kwargs.pkgName)
    : page;
  const normalizedUrlWithoutHash = [...initialUrlParts, normalizedPage].join(
    "/",
  );

  // Default case. We'll then check if the hash should be transformed
  // for a few edge cases.
  url = hash ? `${normalizedUrlWithoutHash}#${hash}` : normalizedUrlWithoutHash;

  // qiskit_ibm_runtime.RuntimeJob
  // qiskit_ibm_runtime.RuntimeJob#qiskit_ibm_runtime.RuntimeJob
  if (itemNames.has(page)) {
    if (hash === page) {
      url = normalizedUrlWithoutHash;
    }

    // Rather than linking to the component like `Function` or `Attribute`, we link to the header.
    // This is necessary because until we implement https://github.com/Qiskit/documentation/issues/1395, the
    // anchor for the component would take you too low in the page, given that the header is above the component.
    // qiskit_ibm_runtime.RuntimeJob#qiskit_ibm_runtime.RuntimeJob.job -> qiskit_ibm_runtime.RuntimeJob#job
    //
    // TODO(#2217): Remove this special case and use the full ID instead.
    if (hash?.startsWith(`${page}.`)) {
      let member = removePrefix(hash, `${page}.`);
      // Also check for inline classes, which often show up on module pages.
      // qiskit_addon_obp.utils.truncating#qiskit_addon_obp.utils.truncating.TruncationErrorBudget.p_norm
      // -> qiskit_addon_obp.utils.truncating#p_norm, whereas without this check
      // it would be qiskit_addon_obp.utils.truncating#TruncationErrorBudget.p_norm.
      if (member.includes(".")) {
        member = member.split(".", 2)[1];
      }
      url = `${normalizedUrlWithoutHash}#${member}`;
    }
  }

  // qiskit_ibm_runtime.QiskitRuntimeService.job -> qiskit_ibm_runtime.QiskitRuntimeService#job
  const pathParts = page.split(".");
  const member = last(pathParts);
  const initialPathParts = initial(pathParts);
  const parentName = initialPathParts.join(".");
  if ("class" === resultsByName[parentName]?.meta.apiType) {
    const normalizedParentName = kwargs.kebabCaseAndShorten
      ? kebabCaseAndShortenPage(parentName, kwargs.pkgName)
      : parentName;
    url = [...initialUrlParts, normalizedParentName].join("/") + "#" + member;
  }

  return lowerCaseIfMarkdownAnchor(url);
}

export function relativizeLink(link: Link): Link | undefined {
  const rewritten = rewriteQiskitAddonLinks(link);
  if (rewritten) return rewritten;

  const priorPrefixToNewPrefix = new Map([
    ["https://qiskit.org/documentation/apidoc/", "/api/qiskit"],
    ["https://qiskit.org/documentation/stubs/", "/api/qiskit"],
    ["https://docs.quantum.ibm.com/", ""],
    ["https://docs.quantum-computing.ibm.com/", ""],
    ["https://quantum.cloud.ibm.com/docs", "/docs"],
    ["https://quantum.cloud.ibm.com/learning", "/learning"],
  ]);
  const priorPrefix = Array.from(priorPrefixToNewPrefix.keys()).find((prefix) =>
    link.url.startsWith(prefix),
  );
  if (!priorPrefix) return;

  let [url, anchor] = link.url.split("#");
  url = removePrefix(url, priorPrefix);
  url = removeSuffix(url, ".html");

  if (anchor && anchor !== url) {
    url = `${url}#${anchor}`;
  }

  const newText = link.url === link.text ? url : undefined;
  const newPrefix = priorPrefixToNewPrefix.get(priorPrefix)!;
  const relativeUrl = removePrefix(path.posix.join(newPrefix, url), "/");
  return { url: `/${relativeUrl}`, text: newText };
}

function rewriteQiskitAddonLinks(link: Link) {
  if (!link.url.startsWith("https://qiskit.github.io/")) return;

  // github.io stubs/apidocs/api URLs are looked up via objects.inv by the caller
  if (/\/(stubs|apidocs|apidoc|api)\//.test(link.url)) return;

  const rest = removePrefix(link.url, "https://qiskit.github.io/");
  const [addonName, ...pathParts] = rest.split("#")[0].split("/");
  if (!addonName || !Pkg.ADDON_NAMES.includes(addonName)) return;

  const anchor = rest.includes("#") ? rest.split("#")[1] : undefined;
  // Guide pages on disk use kebab-case slugs (see hrefToSlug in
  // generateAddonToc.ts), so kebab-case the final segment to match, e.g.
  // `guides/trim_sqd.html` → `guides/trim-sqd`.
  const segments = pathParts.map((s) => removeSuffix(s, ".html"));
  const page = segments.pop();
  if (page) segments.push(kebabCaseAndShortenPage(page, addonName));
  const pagePath = segments.join("/");
  const url = anchor
    ? `/docs/tools/${addonName}/${pagePath}#${anchor}`
    : `/docs/tools/${addonName}/${pagePath}`;
  const newText = link.url === link.text ? url : undefined;
  return { url, text: newText };
}

export async function updateLinks(
  results: HtmlToMdResultWithUrl[],
  kwargs: {
    kebabCaseAndShorten: boolean;
    pkgName: string;
    pkgOutputDir: string;
  },
  maybeObjectsInv?: ObjectsInv,
  allObjectInvs?: Map<string, ObjectsInv>,
): Promise<void> {
  const resultsByName = keyBy(results, (result) => result.meta.apiName!);
  const itemNames = new Set(keys(resultsByName));

  for (const result of results) {
    const output = await unified()
      .use(remarkParse)
      .use(remarkMath)
      .use(remarkGfm)
      .use(remarkMdx)
      .use(() => async (tree: Root) => {
        function isBracketedLiteralLink(textNode?: { value?: string }) {
          if (!textNode?.value) {
            return false;
          }

          const value = textNode.value.trim();
          return value.startsWith("[") && value.endsWith("]");
        }

        visit(tree, "link", (node) => {
          const textNode =
            node.children?.[0]?.type === "text"
              ? node.children?.[0]
              : undefined;

          // ✅ NEW: Skip external links inside reference definitions
          if (/^https?:\/\//.test(node.url) && hasDefinitionAncestor(node)) {
            return;
          }

          const relativizedLink = relativizeLink({
            url: node.url,
            text: textNode?.value,
          });

          if (relativizedLink) {
            node.url = relativizedLink.url;
            if (textNode && relativizedLink.text) {
              textNode.value = relativizedLink.text;
            }
          }
          const resolvedStub = maybeObjectsInv?.resolveStubUrl(
            node.url,
            allObjectInvs,
          );
          if (resolvedStub) {
            node.url = resolvedStub;
          }
          node.url = normalizeUrl(node.url, resultsByName, itemNames, kwargs);
        });
      })
      .use(remarkStringify, remarkStringifyOptions)
      .process(result.markdown);

    result.markdown = output?.toString();
  }

  maybeObjectsInv?.updateUris((uri: string) =>
    normalizeUrl(uri, resultsByName, itemNames, kwargs),
  );
}
