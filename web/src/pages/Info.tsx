import { howPage, privacyPage, results, SELF_HELP_URL } from "../copy";
import { useReveal } from "../effects";
import { SeverityIcon } from "../components/Results";

function Arrow() {
  return (
    <svg aria-hidden="true" viewBox="0 0 16 16" width="16" height="16" className="arrow">
      <path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="2"
        strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function PageHero({ eyebrow, title, lead }: { eyebrow: string; title: string[]; lead: string }) {
  return (
    <section className="page-hero">
      <span className="slab slab-page" aria-hidden="true" />
      <p className="eyebrow" data-reveal>{eyebrow}</p>
      <h1 className="display page-display" data-reveal>
        <span>{title[0]}</span> <span className="highlight">{title[1]}</span>
      </h1>
      <p className="hero-lead" data-reveal>{lead}</p>
    </section>
  );
}

function FinalCall({ title, cta }: { title: string; cta: string }) {
  return (
    <section className="final" data-reveal>
      <span className="slab slab-final" aria-hidden="true" />
      <h2 className="display small-display">{title}</h2>
      <p style={{ marginTop: "2rem" }}>
        <a className="button lime big" href="#/check">{cta} <Arrow /></a>
      </p>
    </section>
  );
}

const delay = (i: number) => ({ transitionDelay: `${i * 90}ms` });

export function HowItWorks() {
  useReveal();
  const p = howPage;
  return (
    <div className="info-page">
      <PageHero eyebrow={p.eyebrow} title={p.title} lead={p.lead} />

      {/* Steps on a vertical timeline */}
      <section className="band">
        <h2 className="section-title" data-reveal>{p.stepsTitle}</h2>
        <ol className="timeline">
          {p.steps.map((s, i) => (
            <li key={s.title} data-reveal style={delay(i)}>
              <span className="step-num">{i + 1}</span>
              <div className="glass timeline-card">
                <h3>{s.title}</h3>
                <p>{s.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* Result labels, each on a little sample of highlighted text */}
      <section className="band">
        <h2 className="section-title" data-reveal>{p.seeTitle}</h2>
        <div className="see-grid">
          {p.see.map((s, i) => (
            <article key={s.label} className={`glass see-card see-${s.tone}`} data-reveal style={delay(i)}>
              <div className="see-head">
                <span className={`tag tag-${s.tone}`}>{s.label}</span>
              </div>
              <p>{s.text}</p>
              <span className={`see-sample hl hl-${s.tone}`} aria-hidden="true" />
            </article>
          ))}
        </div>
      </section>

      {/* Coverage chips */}
      <section className="band">
        <div className="glass cover-card" data-reveal>
          <h2>{p.coverTitle}</h2>
          <p className="muted">{p.coverLead}</p>
          <ul className="chips">
            {p.cover.map((c) => <li key={c}>{c}</li>)}
          </ul>
        </div>
      </section>

      {/* Accuracy on the lime band */}
      <section className="stats" aria-label={p.accuracyTitle}>
        <div className="stats-inner stats-narrow">
          <div className="stat-heading" data-reveal>
            <h2>{p.accuracyTitle}</h2>
            <p>{p.accuracyLead}</p>
          </div>
          {p.accuracy.map((a, i) => (
            <div className="stat" key={a.label} data-reveal style={delay(i + 1)}>
              <span className="stat-value">{a.value}</span>
              <span className="stat-label">{a.label}</span>
            </div>
          ))}
        </div>
        <p className="stats-note" data-reveal>{p.accuracyNote}</p>
      </section>

      {/* Limits */}
      <section className="band">
        <div className="glass limits-card" data-reveal>
          <h2>{p.limitsTitle}</h2>
          <ul className="limits">
            {p.limits.map((l) => (
              <li key={l}>
                <svg aria-hidden="true" viewBox="0 0 16 16" width="18" height="18" className="x-icon">
                  <circle cx="8" cy="8" r="7.25" fill="currentColor" />
                  <path d="M5.5 5.5l5 5m0-5l-5 5" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" />
                </svg>
                {l}
              </li>
            ))}
          </ul>
          <p className="muted">
            {p.helpText}{" "}
            <a className="text-link" href={SELF_HELP_URL} target="_blank" rel="noopener noreferrer">
              {results.helpLink} ↗
            </a>
          </p>
        </div>
      </section>

      <FinalCall title={p.finalTitle} cta={p.cta} />
    </div>
  );
}

const PROMISE_ICONS = [
  // never saved: document with a slash
  "M6 3h7l5 5v12a1 1 0 01-1 1H6a1 1 0 01-1-1V4a1 1 0 011-1zM3 3l18 18",
  // no file name: tag with a slash
  "M3 12l9-9h8v8l-9 9zM15.5 8.5h.01M3 21L21 3",
  // no tracking: eye with a slash
  "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6zM3 3l18 18",
  // gone when you leave: door
  "M14 3H6a1 1 0 00-1 1v16a1 1 0 001 1h8M10 12h11m-3-3l3 3-3 3",
];

export function Privacy() {
  useReveal();
  const p = privacyPage;
  return (
    <div className="info-page">
      <PageHero eyebrow={p.eyebrow} title={p.title} lead={p.lead} />

      {/* Four promises */}
      <section className="band">
        <div className="promise-grid">
          {p.promises.map((item, i) => (
            <article key={item.title} className="glass promise" data-reveal style={delay(i)}>
              <span className="promise-icon">
                <svg aria-hidden="true" viewBox="0 0 24 24" width="26" height="26">
                  <path d={PROMISE_ICONS[i]} fill="none" stroke="currentColor" strokeWidth="1.8"
                    strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </span>
              <h3>{item.title}</h3>
              <p>{item.text}</p>
            </article>
          ))}
        </div>
      </section>

      {/* Journey of a document */}
      <section className="band">
        <h2 className="section-title" data-reveal>{p.flowTitle}</h2>
        <ol className="flow">
          {p.flow.map((f, i) => (
            <li key={f.title} data-reveal style={delay(i)} className={i === p.flow.length - 1 ? "flow-end" : ""}>
              <div className="glass flow-node">
                <span className="flow-num">{i + 1}</span>
                <h3>{f.title}</h3>
                <p>{f.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* What is and isn't logged */}
      <section className="band">
        <h2 className="section-title" data-reveal>{p.logsTitle}</h2>
        <div className="logs">
          <div className="glass log-card" data-reveal>
            <h3><SeverityIcon severity="info" /> {p.logged.title}</h3>
            <ul>{p.logged.items.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
          <div className="glass log-card log-never" data-reveal style={delay(1)}>
            <h3>
              <svg aria-hidden="true" viewBox="0 0 16 16" width="18" height="18" className="x-icon">
                <circle cx="8" cy="8" r="7.25" fill="currentColor" />
                <path d="M5.5 5.5l5 5m0-5l-5 5" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" />
              </svg>
              {p.notLogged.title}
            </h3>
            <ul>{p.notLogged.items.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        </div>
        <p className="ip-note muted" data-reveal>{p.ipNote}</p>
      </section>

      <FinalCall title={p.finalTitle} cta={p.cta} />
    </div>
  );
}
