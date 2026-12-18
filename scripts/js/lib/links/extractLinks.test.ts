// This code is a Qiskit project.
//
// (C) Copyright IBM 2025.
//
// This code is licensed under the Apache License, Version 2.0. You may
// obtain a copy of this license in the LICENSE file in the root directory
// of this source tree or at http://www.apache.org/licenses/LICENSE-2.0.
//
// Any modifications or derivative works of this code must retain this
// copyright notice, and modified files need to carry a notice indicating
// that they have been altered from the originals.

import { expect, test } from "@playwright/test";

import { isExternalLink } from "./extractLinks.js";

test("links to this site are internal", () => {
  expect(isExternalLink("https://quantum.cloud.ibm.com/docs/build")).toBe(
    false,
  );
  expect(isExternalLink("/docs/build")).toBe(false);
});

test("links to other sites are external", () => {
  expect(isExternalLink("https://example.com/docs/build")).toBe(true);
});
