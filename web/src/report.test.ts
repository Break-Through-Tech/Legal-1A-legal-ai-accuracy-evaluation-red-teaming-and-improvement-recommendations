import { describe, expect, it } from "vitest";
import type { Finding } from "./api";
import { diffSides, groupFindings, paragraphPieces, plural } from "./report";

function finding(over: Partial<Finding>): Finding {
  return {
    id: "f1", kind: "statute", status: "not_found", severity: "problem",
    paragraph_index: 0, start: 0, end: 1, text: "x", citation: "AS 1", ...over,
  };
}

describe("paragraphPieces", () => {
  it("returns the whole paragraph when nothing is marked", () => {
    expect(paragraphPieces("abc", [])).toEqual([{ text: "abc", finding: null }]);
  });

  it("does not highlight verified findings", () => {
    const f = finding({ severity: "ok", status: "verified", start: 0, end: 3 });
    expect(paragraphPieces("abc", [f])).toEqual([{ text: "abc", finding: null }]);
  });

  it("splits around a highlight", () => {
    const f = finding({ start: 4, end: 7 });
    const pieces = paragraphPieces("See AS1 now", [f]);
    expect(pieces.map((p) => p.text)).toEqual(["See ", "AS1", " now"]);
    expect(pieces[1].finding).toBe(f);
  });

  it("lets the most severe finding win where they overlap", () => {
    const review = finding({ id: "r", severity: "review", status: "possibly_changed", start: 0, end: 10 });
    const problem = finding({ id: "p", start: 2, end: 5 });
    const pieces = paragraphPieces("0123456789", [review, problem]);
    expect(pieces.map((p) => [p.text, p.finding?.id])).toEqual([
      ["01", "r"], ["234", "p"], ["56789", "r"],
    ]);
  });

  it("keeps every character", () => {
    const text = "The court shall decide under all circumstances.";
    const pieces = paragraphPieces(text, [finding({ start: 4, end: 20 }), finding({ start: 10, end: 30 })]);
    expect(pieces.map((p) => p.text).join("")).toBe(text);
  });

  it("clamps spans past the end of the text", () => {
    const pieces = paragraphPieces("abc", [finding({ start: 1, end: 99 })]);
    expect(pieces.map((p) => p.text)).toEqual(["a", "bc"]);
  });
});

describe("groupFindings", () => {
  it("groups the same problem and keeps document order", () => {
    const a1 = finding({ id: "a1", citation: "AS 9", paragraph_index: 1 });
    const b = finding({ id: "b", citation: "AS 8", paragraph_index: 2 });
    const a2 = finding({ id: "a2", citation: "as 9", paragraph_index: 3 });
    const groups = groupFindings([a1, b, a2], "problem");
    expect(groups.map((g) => g.findings.map((f) => f.id))).toEqual([["a1", "a2"], ["b"]]);
  });

  it("only returns the requested severity", () => {
    expect(groupFindings([finding({ severity: "ok" })], "problem")).toEqual([]);
  });
});

describe("helpers", () => {
  it("pluralizes", () => {
    expect(plural(1, "problem", "problems")).toBe("1 problem");
    expect(plural(3, "problem", "problems")).toBe("3 problems");
  });

  it("splits a diff into the draft and the law", () => {
    const sides = diffSides([
      { op: "same", text: "the court" }, { op: "missing", text: "shall" }, { op: "added", text: "may" },
    ]);
    expect(sides.draft.map((d) => d.text)).toEqual(["the court", "may"]);
    expect(sides.law.map((d) => d.text)).toEqual(["the court", "shall"]);
  });
});
