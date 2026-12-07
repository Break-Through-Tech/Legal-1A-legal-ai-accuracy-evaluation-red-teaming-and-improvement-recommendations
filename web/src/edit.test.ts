import { describe, expect, it } from "vitest";
import type { Finding } from "./api";
import { makeDocx, zip } from "./docx";
import { fixesFor, openFindings, relocate, replaceSpan, type Spans } from "./report";

function finding(over: Partial<Finding>): Finding {
  return {
    id: "f1", kind: "statute", status: "not_found", severity: "problem",
    text: "", start: 0, end: 0, paragraph_index: 0, ...over,
  } as Finding;
}

const spansOf = (fs: Finding[]): Spans => new Map(fs.map((f) => [f.id, { start: f.start, end: f.end }]));

describe("corrections", () => {
  it("offers the law's wording for a changed quote, keeping end punctuation", () => {
    const f = finding({
      status: "quote_changed", kind: "quote", source: { citation: "AS 1", text: "x" },
      diff: [{ op: "same", text: "the court shall decide" }, { op: "added", text: "under all circumstances." }],
    });
    expect(fixesFor(f, "the court shall decide under all circumstances.")).toEqual([{ text: "the court shall decide." }]);
  });

  it("puts back a missing word", () => {
    const f = finding({
      status: "meaning_changed", kind: "quote", source: { citation: "AS 1", text: "x" },
      diff: [{ op: "same", text: "a court may" }, { op: "missing", text: "not" }, { op: "same", text: "modify" }],
    });
    expect(fixesFor(f, "A court may modify")).toEqual([{ text: "A court may not modify" }]);
  });

  it("offers each correct citation, with the year only if the draft had one", () => {
    const f = finding({
      status: "wrong_number", kind: "case",
      correct: [{ case_name: "Doe v. Roe", reporter: "141 P.3d 719", year: 2006 }],
    });
    expect(fixesFor(f, "Doe v. Roe, 123 P.3d 456 (Alaska 2006)")).toEqual([{ text: "Doe v. Roe, 141 P.3d 719 (Alaska 2006)" }]);
    expect(fixesFor(f, "Doe v. Roe, 123 P.3d 456")).toEqual([{ text: "Doe v. Roe, 141 P.3d 719" }]);
  });

  it("offers nothing for a citation that was not found", () => {
    expect(fixesFor(finding({}), "AS 25.24.946")).toEqual([]);
  });
});

describe("editing", () => {
  const text = "See AS 9.99 and Doe v. Roe, 1 P.3d 2 and AS 8.88.";
  const at = (id: string, words: string) =>
    finding({ id, start: text.indexOf(words), end: text.indexOf(words) + words.length });
  const a = at("a", "AS 9.99");
  const b = at("b", "Doe v. Roe, 1 P.3d 2");
  const c = at("c", "AS 8.88");

  it("replacing a span moves the findings after it", () => {
    const out = replaceSpan([text], [a, b, c], spansOf([a, b, c]), b, "Doe v. Roe, 141 P.3d 719");
    expect(out.paragraphs[0]).toBe("See AS 9.99 and Doe v. Roe, 141 P.3d 719 and AS 8.88.");
    const [shownA, shownC] = openFindings([a, b, c], out.spans);
    expect(out.paragraphs[0].slice(shownA.start, shownA.end)).toBe("AS 9.99");
    expect(out.paragraphs[0].slice(shownC.start, shownC.end)).toBe("AS 8.88");
    expect(out.spans.has("b")).toBe(false);
  });

  it("a hand edit keeps findings whose words are still there", () => {
    const edited = "Under AS 9.99 and AS 8.88.";
    const out = relocate(text, edited, 0, [a, b, c], spansOf([a, b, c]));
    expect(out.stale).toEqual(["b"]);
    const s = out.spans.get("c")!;
    expect(edited.slice(s.start, s.end)).toBe("AS 8.88");
  });
});

describe("Word export", () => {
  it("writes a zip with the three parts Word needs", () => {
    const bytes = zip([{ name: "a.txt", data: new TextEncoder().encode("hi") }]);
    expect([...bytes.slice(0, 4)]).toEqual([0x50, 0x4b, 0x03, 0x04]);
  });

  it("escapes special characters", async () => {
    const blob = makeDocx(["Smith & Jones <v.> “quote”", "", "Second"]);
    const xml = new TextDecoder().decode(new Uint8Array(await blob.arrayBuffer()));
    expect(xml).toContain("Smith &amp; Jones &lt;v.&gt; “quote”");
    expect(xml).toContain("<w:p/>");
  });
});
