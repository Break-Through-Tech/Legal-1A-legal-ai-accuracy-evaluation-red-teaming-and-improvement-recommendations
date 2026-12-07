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
  it("counts problems, singular and plural", () => {
    expect(verdictTitle(report({ verdict: "problems", problems: 1 }))).toBe("1 problem found");
    expect(verdictTitle(report({ verdict: "problems", problems: 4 }))).toBe("4 problems found");
  });

  it("says what was checked", () => {
    const r = report({ verdict: "problems", problems: 4, citations_checked: 31, quotes_checked: 15 });
    expect(verdictDetail(r)).toBe("We checked 31 citations and 15 quotes.");
    expect(verdictDetail(report({ verdict: "problems", problems: 1, citations_checked: 1 })))
      .toBe("We checked 1 citation.");
  });

  it("reassures only when the document is clear", () => {
    const r = report({ verdict: "clear", citations_checked: 1, quotes_checked: 1 });
    expect(verdictTitle(r)).toBe("No problems found");
    expect(verdictDetail(r)).toBe("We checked 1 citation and 1 quote. Each one we could check exists, and quoted law matches.");
  });

  it("explains when there was nothing to check", () => {
    const r = report({ verdict: "nothing_found" });
    expect(verdictTitle(r)).toBe("No Alaska citations found");
    expect(verdictDetail(r)).toContain("Nothing in this document matched.");
  });
});
