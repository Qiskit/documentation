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

import { expect, test } from "@playwright/test";
import { unlink, stat } from "fs/promises";

import { ObjectsInv, type ObjectsInvEntry } from "./objectsInv.js";

const TEST_FOLDER = "scripts/js/lib/api/testdata/";
const TEMP_FOLDER = "scripts/js/lib/api/testdata/temp/";

test.describe("objects.inv", () => {
  test.afterAll(async () => {
    try {
      await stat(TEMP_FOLDER + "objects.inv");
      await unlink(TEMP_FOLDER + "objects.inv");
    } catch {
      // file doesn't exist, nothing to clean up
    }
  });

  test("read file and decompress", async () => {
    const objectsInv = await ObjectsInv.fromFile(TEST_FOLDER, "Python");

    expect(objectsInv.preamble).toEqual(
      "# Sphinx inventory version 2\n" +
        "# Project: Qiskit\n" +
        "# Version: 0.45\n" +
        "# The remainder of this file is compressed using zlib.\n",
    );

    // Spot-check that specific API symbol entries are present.
    const urisToFind = [
      "stubs/qiskit.algorithms.AlgorithmJob.html#qiskit.algorithms.AlgorithmJob.job_id",
      "stubs/qiskit.algorithms.FasterAmplitudeEstimation.html#qiskit.algorithms.FasterAmplitudeEstimation.sampler",
      "stubs/qiskit.algorithms.Grover.html#qiskit.algorithms.Grover.quantum_instance",
      "apidoc/assembler.html#qiskit.assembler.disassemble",
    ];
    for (const uri of urisToFind) {
      expect(objectsInv.entries.some((e) => e.uri === uri)).toBe(true);
    }

    // Spot-check a known dispname.
    expect(objectsInv.entries.some((e) => e.dispname === "FakeOslo")).toBe(
      true,
    );
  });

  test("write file and re-read matches original", async () => {
    const originalObjectsInv = await ObjectsInv.fromFile(TEST_FOLDER, "Python");
    await originalObjectsInv.write(TEMP_FOLDER);

    const newObjectsInv = await ObjectsInv.fromFile(TEMP_FOLDER, "Python");
    expect(originalObjectsInv.entries.length).toEqual(
      newObjectsInv.entries.length,
    );
    expect(originalObjectsInv.preamble).toEqual(newObjectsInv.preamble);
    expect(originalObjectsInv.entriesString()).toEqual(
      newObjectsInv.entriesString(),
    );
  });

  test("URI transform works correctly", () => {
    const preamble = `# Simple preamble\n`;
    // Use nonsense transform function to check things are actually changing
    const transformFunction = (x: string) => x.replaceAll("i", "a");
    const entries: ObjectsInvEntry[] = [
      {
        name: "qiskit_ibm_runtime.RuntimeJob.job_id",
        domainAndRole: "py:method",
        priority: "1",
        uri: "qiskit_ibm_runtime.RuntimeJob#qiskit_ibm_runtime.RuntimeJob.job_id",
        dispname: "-",
      },
      {
        name: "search",
        domainAndRole: "std:label",
        priority: "-1",
        uri: "search.html",
        dispname: "Search Page",
      },
      {
        name: "release notes_ignis_0.5.0",
        domainAndRole: "std:label",
        priority: "-1",
        uri: "legacy_release_notes.html#release-notes-ignis-0-5-0",
        dispname: "Ignis 0.5.0",
      },
    ];

    const objectsInv = new ObjectsInv(preamble, entries);
    objectsInv.updateUris(transformFunction);
    expect(objectsInv.entries.map((i) => i.uri)).toEqual([
      "qaskat_abm_runtame.RuntameJob#qaskat_abm_runtame.RuntameJob.job_ad",
      "search",
      "legacy_release_notes#release-notes-agnas-0-5-0",
    ]);
  });

  test("C entries are filtered correctly", async () => {
    const entries: ObjectsInvEntry[] = [
      // These entries are valid
      "QkBitTerm cpp:type 1 cdoc/qk-bit-term.html#_CPPv49$ -",
      "qk_bitterm_label cpp:function 1 cdoc/qk-bit-term.html#_CPPv416qk_bitterm_label9QkBitTerm -",
      "qk_bitterm_label::bit_term cpp:functionParam 1 cdoc/qk-bit-term.html#_CPPv416qk_bitterm_label9QkBitTerm -",

      // These entries are from doxygen but do not appear in the final markdown so should be filtered out
      "group___qk_bit_term_1gad8255603d800498cc15ac43da08b11a3 std:label -1 cdoc/qk-bit-term.html#$ -",
      "group___qk_obs_1ga01248a05a0c005c42670601c9883a75c std:label -1 cdoc/qk-obs.html#$ -",
      "group___qk_obs_term_1ga45426b47c2fb82c7296a353a57933724 std:label -1 cdoc/qk-obs-term.html#$ -",
      "struct_qk_obs_term std:label -1 cdoc/qk-obs-term.html#$ -",
    ]
      .map((line) => ObjectsInv.lineToEntry(line, "C"))
      .filter((e): e is ObjectsInvEntry => e !== null);

    expect(
      entries.map((e) =>
        [e.name, e.domainAndRole, e.priority, e.uri, e.dispname].join(" "),
      ),
    ).toEqual([
      "QkBitTerm cpp:type 1 qk-bit-term.html#qkbitterm -",
      "qk_bitterm_label cpp:function 1 qk-bit-term.html#qk_bitterm_label -",
      "qk_bitterm_label::bit_term cpp:functionParam 1 qk-bit-term.html#qk_bitterm_label -",
    ]);
  });

  test("C entries are transformed correctly", async () => {
    const testCases: [{ name: string; uri: string }, string][] = [
      // These should just have the 'cdoc/' removed and the anchor normalized
      [
        { name: "QkBitTerm", uri: "cdoc/qk-bit-term.html#_CPPv49QkBitTerm" },
        "qk-bit-term.html#qkbitterm",
      ],
      [
        {
          name: "qk_bitterm_label",
          uri: "cdoc/qk-bit-term.html#_CPPv416qk_bitterm_label9QkBitTerm",
        },
        "qk-bit-term.html#qk_bitterm_label",
      ],

      // Attributes should point to their parents
      [
        {
          name: "qk_bitterm_label::bit_term",
          uri: "cdoc/qk-bit-term.html#_CPPv416qk_bitterm_label9QkBitTerm",
        },
        "qk-bit-term.html#qk_bitterm_label",
      ],
      [
        {
          name: "QkCircuitInstruction.num_qubits",
          uri: "cdoc/qk-circuit.html#c.$",
        },
        "qk-circuit.html#qkcircuitinstruction",
      ],

      // Map these labels to their objects
      [
        {
          name: "structQkObsTerm_1a14ff1665641903565439ad9877fd2c8e",
          uri: "cdoc/qk-obs-term.html#structQkObsTerm_1a14ff1665641903565439ad9877fd2c8e",
        },
        "qk-obs-term.html#qkobsterm",
      ],
      [
        {
          name: "structQkObsTerm_1autotoc_md2",
          uri: "cdoc/qk-obs-term.html#structQkObsTerm_1autotoc_md2",
        },
        "qk-obs-term.html#qkobsterm",
      ],
    ];
    for (const [{ name, uri }, expectedUri] of testCases) {
      expect(ObjectsInv.transformCApiUri(uri, name)).toEqual(expectedUri);
    }
  });

  test("resolveStubUrl handles packages that publish their API under api/", () => {
    // samplomatic's GitHub Pages site uses `api/auto/...`, while the std:doc
    // entries in its inventory use the `apidocs/` prefix of the Sphinx artifact.
    const samplomaticInv = new ObjectsInv("", [
      {
        name: "apidocs/auto/samplomatic.quantum_program.QuantumProgram",
        domainAndRole: "std:doc",
        priority: "-1",
        uri: "auto/quantum-program-quantum-program",
        dispname: "-",
      },
    ]);
    const allInvs = new Map([["samplomatic", samplomaticInv]]);
    const otherInv = new ObjectsInv("", []);
    expect(
      otherInv.resolveStubUrl(
        "https://qiskit.github.io/samplomatic/api/auto/samplomatic.quantum_program.QuantumProgram.html#samplomatic.quantum_program.QuantumProgram",
        allInvs,
      ),
    ).toEqual(
      "/docs/api/samplomatic/auto/quantum-program-quantum-program#samplomatic.quantum_program.QuantumProgram",
    );
  });
});
