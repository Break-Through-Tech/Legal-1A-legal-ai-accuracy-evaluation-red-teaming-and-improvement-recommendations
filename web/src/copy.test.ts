import { describe, expect, it } from "vitest";
import type { Report } from "./api";
import { verdictDetail, verdictTitle } from "./copy";

function report(summary: Partial<Report["summary"]>): Report {
  return {
    summary: {
      verdict: "clear", problems: 0, to_review: 0, cannot_check: 0, verified: 0,
      citations_checked: 0, quotes_checked: 0, ...summary,
    },
    paragraphs: [], findings: [],
  } as unknown as Report;
}

describe("verdict wording", () => {
  it("counts issues, singular and plural", () => {
    expect(verdictTitle(report({ verdict: "problems", problems: 1 }))).toBe("1 issue found");
    expect(verdictTitle(report({ verdict: "problems", problems: 4 }))).toBe("4 issues found");
  });

  it("says what was checked", () => {
    const r = report({ verdict: "problems", problems: 4, citations_checked: 31, quotes_checked: 15 });
    expect(verdictDetail(r)).toBe("31 citations and 15 quotations reviewed.");
    expect(verdictDetail(report({ verdict: "problems", problems: 1, citations_checked: 1 })))
      .toBe("1 citation reviewed.");
  });

  it("reassures only when the document is clear", () => {
    const r = report({ verdict: "clear", citations_checked: 1, quotes_checked: 1 });
    expect(verdictTitle(r)).toBe("No issues found");
    expect(verdictDetail(r)).toBe("1 citation and 1 quotation reviewed. Every citation that could be verified exists, and all quoted law matches the source text.");
  });

  it("explains when there was nothing to check", () => {
    const r = report({ verdict: "nothing_found" });
    expect(verdictTitle(r)).toBe("No Alaska citations found");
    expect(verdictDetail(r)).toContain("No matching citations were found in this document.");
  });
});
