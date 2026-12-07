import { LAW_AS_OF, SELF_HELP_URL } from "../copy";

export function HowItWorks() {
  return (
    <article className="prose">
      <h1>How it works</h1>

      <ol className="steps">
        <li><strong>Upload your papers.</strong> A Word file, a PDF or pasted text.</li>
        <li><strong>We look up every citation.</strong> Each statute, court rule and case is checked against Alaska law.</li>
        <li><strong>We compare every quote.</strong> Quoted law is compared word by word with the real text.</li>
      </ol>

      <h2>What you'll see</h2>
      <ul className="legend-list">
        <li><span className="tag tag-problem">Not found</span> The law or case doesn't appear in Alaska law. It may be made up.</li>
        <li><span className="tag tag-problem">Wrong citation number</span> The case is real, but its number is wrong. We show the right one.</li>
        <li><span className="tag tag-problem">Quote doesn't match</span> Words in quotation marks differ from the law. We show both.</li>
        <li><span className="tag tag-review">Worded differently</span> Copied wording with small changes. Usually fine.</li>
        <li><span className="tag tag-info">Couldn't check</span> Outside Alaska family law, so not checked.</li>
      </ul>

      <h2>What it covers</h2>
      <p>
        Alaska family law: Title 25 of the Alaska Statutes, the domestic-violence chapters
        (AS 18.65 and 18.66), the Alaska Civil and Evidence Rules, and Alaska family-law
        court decisions. Law as of {LAW_AS_OF}.
      </p>

      <h2>How well it works</h2>
      <p>
        We tested it on 200 sample family-court documents. It flagged all 103 that contained
        made-up or wrong citations, and 1 of the 97 that didn't.
      </p>
      <p>
        It reliably catches words added to a quote. It can miss smaller changes, like one word
        swapped for another. Compare important quotes with the law yourself.
      </p>

      <h2>What it doesn't do</h2>
      <ul>
        <li>It doesn't check whether the law supports your argument.</li>
        <li>It doesn't check law from other states or federal law.</li>
        <li>It isn't legal advice. For help with your case, visit the{" "}
          <a href={SELF_HELP_URL} target="_blank" rel="noopener noreferrer">Family Law Self-Help Center</a>.</li>
      </ul>

      <p><a className="button primary" href="#/">Check a document</a></p>
    </article>
  );
}

export function Privacy() {
  return (
    <article className="prose">
      <h1>Privacy</h1>
      <ul className="plain-list">
        <li><strong>We never save your document.</strong> It's checked in memory and discarded right away.</li>
        <li><strong>We never see your file's name.</strong> Only its type (Word, PDF or text) is sent.</li>
        <li><strong>No account, no tracking.</strong> No sign-up, no ads, no analytics, and no outside fonts or scripts.</li>
        <li><strong>Nothing stays in your browser.</strong> Your results disappear when you close or reload the page.</li>
        <li><strong>Leave quickly.</strong> The “Leave site” button at the top opens a weather search. Using Back won't return here.</li>
      </ul>
      <p className="muted">
        Our server logs only the file size, how long the check took and whether problems were found.
        Never any text from your document.
      </p>
      <p><a className="button primary" href="#/">Check a document</a></p>
    </article>
  );
}
