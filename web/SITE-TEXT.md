# Site text


Clear, impactful, and trustworthy website copy—structured page by page to instantly engage visitors and build confidence.


**How to rewrite:**
- Edit the **Text** column directly in this file. When you're done, I'll put your wording into the code.
- The **Key** column is where each line lives in `web/src/copy.ts`. Leave it as is.
- Text in `{curly braces}` is filled in automatically, for example `{n}` is a number.
- Lines marked *(other file)* aren't in `copy.ts`; their location is given.


**Core Messaging Principles:**
- Clear & Direct: Plain language that builds trust immediately without confusing legal jargon.
- High Impact: Focus on protecting users, saving time, and ensuring total accuracy before filing.


---


## Every page


### Header and footer


| Where | Text | Key |
|---|---|---|
| Site name (header, footer) | ProseAI | `SITE_NAME` |
| Header link | How it works | `footer.how` |
| Header link | Privacy | `footer.privacy` |
| Header button (green, beside the glass bar) | Check document | `nav.cta` |
| Footer line | ProseAI verifies citations. It does not provide legal advice. | `footer.notAdvice` |
| Footer line | Alaska law as of {August 2026}. | `footer.lawAsOf`, date in `LAW_AS_OF` |
| Footer links | How it works · Privacy | `footer.how`, `footer.privacy` |


### Search engines and link previews *(other file: `web/index.html`)*


| Where | Text |
|---|---|
| Browser tab title | ProseAI · Alaska Citation Check |
| Description shown in search results | Instantly verify legal citations in your Alaska family court documents. Protect your case by catching incorrect quotes and invalid citations before filing. |


---


## 1. Landing page (`#/`)


### Hero


| Where | Text | Key |
|---|---|---|
| Small label above headline | Confidential • Alaska Family Court | `landing.eyebrow` |
| Headline, line 1 (white) | File with confidence | `landing.title[0]` |
| Headline, line 2 (lime) | Verify citations in seconds | `landing.title[1]` |
| Paragraph | AI tools and manual drafting can introduce invalid case law and altered quotations. Verify your custody, divorce or support filing against Alaska statutes, court rules and case law before you submit it. | `landing.lead` |
| Main button | Check a document | `landing.cta` |
| Second button | How it works | `landing.secondary` |
| Glass badge | Checked against Alaska law | `landing.badge` |


### Scroll preview (the sample results screen that sharpens as you scroll)


| Where | Text | Key |
|---|---|---|
| Sample verdict | 3 issues found | `landing.mock.verdict` |
| Sample card 1 | Not found / AS 25.24.946 | `landing.mock.cards[0]` |
| Sample card 2 | Incorrect citation number / Doe v. Roe, 123 P.3d 456 | `landing.mock.cards[1]` |
| Sample card 3 | Quotation does not match the law / "… ~~may~~ shall consider …" | `landing.mock.cards[2]` |
| Sample document, paragraph 1 | Custody is decided in the best interests of the child under **AS 25.24.946**. The court **"may consider the child's preference"** when the child is old enough. | *(other file: `web/src/pages/Landing.tsx`)* |
| Sample document, paragraph 2 | In **Doe v. Roe, 123 P.3d 456**, the supreme court held that shared custody requires parents who can cooperate. | *(other file: `web/src/pages/Landing.tsx`)* |
| Heading under the preview | Every issue, highlighted in your document | `landing.showcaseTitle` |
| Paragraph under the preview | Each issue is marked where it appears, alongside the text of the law. | `landing.showcaseLead` |


**Bold** marks the highlighted parts. The sample is made up for illustration.


### What ProseAI detects


| Where | Text | Key |
|---|---|---|
| Section heading | What ProseAI detects | `landing.catchesTitle` |
| Card 01 title | Nonexistent citations | `landing.catches[0].title` |
| Card 01 text | Statutes, rules and cases that do not exist in Alaska law. | `landing.catches[0].text` |
| Card 01 example | Smith v. Jones, 512 P.3d 88 | `landing.catches[0].example` |
| Card 02 title | Incorrect citation numbers | `landing.catches[1].title` |
| Card 02 text | Real cases cited with the wrong number, with the correct citation provided. | `landing.catches[1].text` |
| Card 02 example | 123 P.3d 456 → 141 P.3d 719 | `landing.catches[1].example` |
| Card 03 title | Altered quotations | `landing.catches[2].title` |
| Card 03 text | Quoted law with words added, substituted or omitted. | `landing.catches[2].text` |
| Card 03 example | "shall decide" → "may decide" | `landing.catches[2].example` |


### Lime stats band


| Where | Text | Key |
|---|---|---|
| Stat 1 | **103/103** test documents with citation errors detected | `landing.stats[0]` |
| Stat 2 | **Seconds** to review a complete filing | `landing.stats[1]` |
| Stat 3 | **0** documents retained | `landing.stats[2]` |


### Steps


| Where | Text | Key |
|---|---|---|
| Section heading | A three-step process | `landing.stepsTitle` |
| Step 1 | **Upload**: Submit a Word file, a PDF or pasted text. | `landing.steps[0]` |
| Step 2 | **Verify**: Every statute, rule, case and quotation is checked against Alaska law. | `landing.steps[1]` |
| Step 3 | **Review**: Each issue is shown in your document, alongside the text of the law. | `landing.steps[2]` |


### Privacy card


| Where | Text | Key |
|---|---|---|
| Heading | Your legal documents remain confidential | `landing.privacyTitle` |
| Point 1 | Documents are never stored. | `landing.privacy[0]` |
| Point 2 | File names are never transmitted. | `landing.privacy[1]` |
| Point 3 | No advertising or tracking. | `landing.privacy[2]` |
| Link | Read our privacy commitments | `landing.privacyLink` |


### Closing section and floating button


| Where | Text | Key |
|---|---|---|
| Heading | Verify your filing before you submit it | `landing.finalTitle` |
| Paragraph | Results in seconds. | `landing.finalLead` |
| Button | Check a document | `landing.cta` |
| Floating button | Check now | `landing.pillCta` |


---


## 2. Checker (`#/check`)


### Upload


| Where | Text | Key |
|---|---|---|
| Headline | Verify your court filing | `home.title` |
| Paragraph | Detect invalid statutes, misquoted passages and nonexistent cases before you submit your Alaska family law filing. | `home.lead` |
| Drop area | Drag and drop your document here | `home.drop` |
| Button | Select a file | `home.choose` |
| Small print | Word, PDF or text · up to 25 MB | `home.types` |
| Link (upload mode) | Paste text instead | `home.pasteToggle` |
| Link (paste mode) | Upload a file instead | `home.fileToggle` |
| Text box placeholder | Paste the text of your court filing here. | `home.pastePlaceholder` |
| Text box label (screen readers only) | Paste your document text | `home.pasteLabel` |
| Button (paste mode) | Check document | `home.check` |
| Three ticks | Confidential · Checked Against Alaska Law · Transparent Findings | `home.trust` |


### While checking


| Where | Text | Key |
|---|---|---|
| Heading while a file uploads | Uploading… {n}% | `checking.uploading` |
| Paragraph while a file uploads | Large files may take up to a minute on slower connections. Pasting the text is faster. | `checking.uploadingDetail` |
| Heading | Checking your document… | `checking.title` |
| Paragraph | Verifying each citation and quotation against Alaska law. | `checking.detail` |


### Results: verdict (one of three)


| When | Heading | Paragraph | Key |
|---|---|---|---|
| Problems found | {n} issue(s) found | {n} citations and {n} quotations reviewed. | `verdictTitle`, `verdictDetail` |
| No problems | No issues found | {n} citations and {n} quotations reviewed. Every citation that could be verified exists, and all quoted law matches the source text. | `verdictTitle`, `verdictDetail` |
| Nothing to check | No Alaska citations found | ProseAI reviews Alaska family-law statutes, court rules and cases. No matching citations were found in this document. | `verdictTitle`, `verdictDetail` |


### Results: everything else


| Where | Text | Key |
|---|---|---|
| Note under the verdict | This review confirms that cited law exists and is quoted accurately. It does not assess whether the law supports your case. | `results.scopeNote` |
| Button | Check another document | `results.again` |
| Button | Print or save as PDF | `results.print` |
| Collapsed section | Worded differently from the law | `results.reviewTitle` |
| Its explanation | This text appears to be copied from the law with minor changes. Without quotation marks, this is typically acceptable. | `results.reviewNote` |
| Collapsed section | Could not be checked | `results.infoTitle` |
| Collapsed section | Verified in Alaska law | `results.okTitle` |
| Document heading | Your document · {n} marks | `results.documentTitle`, `results.mark(s)` |
| Card tooltip (the whole card is clickable and jumps to the spot) | Show in document | `results.showInDocument` |
| Card button (changed quotation) | Accept correction | `results.accept` |
| Card button (beside each correct citation) | Use this citation | `results.useCitation` |
| Card link | Edit in document | `results.editHere` |
| Card status after a fix | Corrected / Edited | `results.corrected`, `results.edited` |
| Document button | Edit document / Done editing | `results.editDocument`, `results.doneEditing` |
| Document heading count | {n} change(s) made | `results.changes` |
| Note while editing | Edits stay on this page only and are cleared when you leave. Download the document to keep them. | `results.editNote` |
| Button after edits | Check edited document | `results.recheck` |
| Download buttons | Download Word (.docx) · Download text (.txt) | `results.downloadWord`, `results.downloadText` |
| Note under downloads | Downloads contain the text only. Formatting such as bold and headings is not preserved. | `results.exportNote` |
| Card note | Appears {n} times | `results.appears` |
| Copy button (correct case citation) | Copy | `results.copy` |
| Copy button (quote) | Copy the text of the law | `results.copyLaw` |
| After copying | Copied | `results.copied` |
| Comparison label | Your document | `results.yourDocument` |
| Comparison label | The law states ({citation}) | `results.lawSays` |
| Legend: red words | not in the law | `results.added` |
| Legend: green words | omitted | `results.missing` |
| Help box heading | Need assistance with your case? | `results.helpTitle` |
| Help box text | The **[Alaska Court System's Family Law Self-Help Center]** offers free forms and guidance. | `results.help`, `SELF_HELP_NAME` |


### Results: card labels and explanations


| Label (`STATUS_LABEL`) | Explanation (`explain()`) |
|---|---|
| Not found (a statute) | This statute was not found in the Alaska Statutes and may not exist. |
| Not found (a court rule) | This rule was not found in the Alaska Civil or Evidence Rules and may not exist. |
| Not found (a case) | This case was not found among Alaska family-law decisions. It may not exist, or it may fall outside the scope of this review. |
| Incorrect citation number | This case exists, but the citation number is incorrect. Alaska court records list it as: *(the correct citation follows)* |
| Quotation does not match the law | The quoted text does not match the law. |
| Alters the meaning of the law | This text appears to be copied from the law, but it {reason}, which alters the meaning of the law. *({reason} is one of: leaves out “not”, adds “all”, changes “shall” to “may”, changes a number…)* |
| Worded differently | *(no explanation; the section explanation covers it)* |
| Could not be checked (a quote) | The source of this quotation could not be identified, so it was not checked. |
| Could not be checked (a citation) | This falls outside Alaska family law and was not checked. |
| Verified | *(list only, no explanation)* |


### Error screen


| Where | Text | Key |
|---|---|---|
| Heading | This document could not be checked | `errors.title` |
| Button | Try again | `errors.retry` |
| Message | *(one of the messages under [Error messages](#error-messages))* | |


---


## 3. How it works (`#/how`)


| Where | Text | Key |
|---|---|---|
| Small label | How it works | `howPage.eyebrow` |
| Headline, line 1 (white) | From upload | `howPage.title[0]` |
| Headline, line 2 (lime) | to results in seconds | `howPage.title[1]` |
| Paragraph | How your document is reviewed, and what the results show. | `howPage.lead` |
| Section heading | Three steps | `howPage.stepsTitle` |
| Step 1 | **Upload your document**: Submit a Word file or PDF, or paste the text. Up to 25 MB. | `howPage.steps[0]` |
| Step 2 | **Every citation is verified**: Each statute, court rule and case is checked against Alaska law. | `howPage.steps[1]` |
| Step 3 | **Every quotation is compared**: Quoted law is compared word for word with the source text. | `howPage.steps[2]` |
| Section heading | Understanding your results | `howPage.seeTitle` |
| Card (red) | **Not found**: The statute, rule or case does not appear in Alaska law and may be fabricated. | `howPage.see[0]` |
| Card (red) | **Incorrect citation number**: The case exists, but its citation number is incorrect. The correct citation is provided. | `howPage.see[1]` |
| Card (red) | **Quotation does not match**: Words in quotation marks differ from the law. Both versions are shown. | `howPage.see[2]` |
| Card (red) | **Alters the meaning of the law**: Copied text with a change that alters the rule, such as an omitted “not”. | `howPage.see[3]` |
| Card (amber) | **Worded differently**: Text that closely follows the law with minor changes. Typically acceptable. | `howPage.see[4]` |
| Card (grey) | **Could not be checked**: Outside the scope of Alaska family law. | `howPage.see[5]` |
| Card heading | Scope of coverage | `howPage.coverTitle` |
| Card text | Alaska family law, as of {August 2026}. | `howPage.coverLead` |
| Chips | Alaska Statutes Title 25 · Domestic violence: AS 18.65 and 18.66 · Alaska Civil Rules · Alaska Evidence Rules · Alaska family-law court decisions | `howPage.cover` |
| Lime band heading | Accuracy | `howPage.accuracyTitle` |
| Lime band text | Tested on 200 sample family-court documents. | `howPage.accuracyLead` |
| Stat 1 | **103/103** documents with citation errors flagged | `howPage.accuracy[0]` |
| Stat 2 | **2/97** error-free documents flagged in error | `howPage.accuracy[1]` |
| Note under stats | Altered wording inside quotation marks is flagged in red. Law copied without quotation marks is flagged in red when a change alters the rule, such as an omitted “not” or “shall” changed to “may”. Minor rewording is listed under “Worded differently.” | `howPage.accuracyNote` |
| Card heading | Limitations | `howPage.limitsTitle` |
| ✕ list | It does not evaluate whether the law supports your argument. · It does not cover the law of other states or federal law. · It does not provide legal advice. | `howPage.limits` |
| Card text | For assistance with your case, the **[Alaska Court System's Family Law Self-Help Center]** offers free forms and guidance. | `howPage.help`, `SELF_HELP_NAME` |
| Closing heading | Verify your filing | `howPage.finalTitle` |
| Closing button | Check a document | `howPage.cta` |


---


## 4. Privacy (`#/privacy`)


| Where | Text | Key |
|---|---|---|
| Small label | Privacy | `privacyPage.eyebrow` |
| Headline, line 1 (white) | Your information | `privacyPage.title[0]` |
| Headline, line 2 (lime) | remains confidential | `privacyPage.title[1]` |
| Paragraph | Family court filings contain highly sensitive personal information. ProseAI is designed never to retain it. | `privacyPage.lead` |
| Promise 1 | **Never stored**: Your document is processed in memory and discarded immediately afterward. | `privacyPage.promises[0]` |
| Promise 2 | **No file names**: Only the file type (Word, PDF or text) is transmitted, never the file name. | `privacyPage.promises[1]` |
| Promise 3 | **No tracking**: No advertising or analytics, and no third-party fonts or scripts. | `privacyPage.promises[2]` |
| Promise 4 | **Cleared when you leave**: Results are cleared when you close or reload the page. | `privacyPage.promises[3]` |
| Section heading | How your document is handled | `privacyPage.flowTitle` |
| Flow 1 | **Your device**: You select a file. | `privacyPage.flow[0]` |
| Flow 2 | **Verification**: Processed in memory and never written to disk. | `privacyPage.flow[1]` |
| Flow 3 | **Your results**: Returned to your screen. | `privacyPage.flow[2]` |
| Flow 4 | **Deleted**: Nothing is retained. | `privacyPage.flow[3]` |
| Section heading | What our server records | `privacyPage.logsTitle` |
| Card "Recorded" | File type and size · Processing time · Whether issues were found | `privacyPage.logged` |
| Card "Never recorded" | Any text from your document · Names, addresses or case details · File names | `privacyPage.notLogged` |
| Note | To prevent abuse, your IP address is held in memory for approximately 10 minutes to count checks. It is never recorded. | `privacyPage.ipNote` |
| Closing heading | Verify your filing with confidence | `privacyPage.finalTitle` |
| Closing button | Check a document | `privacyPage.cta` |


**The privacy page makes promises the code must keep.** If you change what it promises, tell me, so the code can be checked against the new wording. Today:
- "Never written down" holds only when the server runs with `--no-access-log`.
- "About 10 minutes" matches the rate limiter's setting.


---


## Error messages


These appear on the error screen. Some come from the browser before anything is sent, and some from the server.


| When | Text | Where |
|---|---|---|
| Wrong file type | Upload a Word (.docx), PDF or text file. | `web/src/api.ts`, `api/app.py`, `src/citation_extractor/check.py` |
| File over 25 MB | The file is too big. The limit is 25 MB. Open the file, copy all of its text, and choose “Paste text instead.” | `web/src/api.ts`, `api/app.py` |
| Empty file | The file is empty. | `web/src/api.ts`, `api/app.py` |
| Empty paste | Paste the text of your document. | `web/src/api.ts`, `api/app.py`, `check.py` |
| Pasted text too long | The text is too long. The limit is 200,000 characters. | `web/src/api.ts`, `api/app.py` |
| Uploaded file has too much text | This document is too long to check. The limit is about 100 pages (200,000 characters). Try checking it in parts. | `api/app.py` |
| Too many people checking at once | The service is busy. Please try again in a minute. | `api/app.py` |
| Can't reach the server | The service could not be reached. Please check your internet connection and try again. | `web/src/api.ts` |
| Broken Word file | This Word file could not be opened. Please save it again, or paste the text. | `check.py` |
| Broken PDF | This PDF could not be opened. Please paste the text instead. | `check.py` |
| Scanned PDF (no text) | This PDF has no readable text. It may be scanned. Paste the text instead. | `check.py` |
| Password-protected PDF | This PDF is password-protected. Remove the password or paste the text. | `check.py` |
| File with no text | This file has no text. | `check.py` |
| Text file in an odd encoding | This file could not be read. Please paste the text instead. | `check.py` |
| Too many checks | Too many checks in a short period. Please wait a few minutes and try again. | `api/app.py` |
| Server full | The service is busy. Please try again in a minute. | `api/app.py` |
| Took too long | This document took too long to check. Please try a shorter document. | `api/app.py` |
| Server bug | An unexpected error occurred. Please try again. | `api/app.py` |
| Anything else | An unexpected error occurred. Please try again. | `web/src/api.ts`, `web/src/App.tsx` |

Wherever the Alaska Court System's Family Law Self-Help Center is named, the name links to https://courts.alaska.gov/shc/family/index.htm (opens in a new tab).
