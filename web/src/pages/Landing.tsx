import { landing } from "../copy";
import { useNearBottom, useReveal, useScrolledPast, useScrollProgress } from "../effects";
import { SeverityIcon } from "../components/Results";

function Arrow() {
  return (
    <svg aria-hidden="true" viewBox="0 0 16 16" width="16" height="16" className="arrow">
      <path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="2"
        strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Landing() {
  useReveal();
  const showcase = useScrollProgress<HTMLDivElement>();
  const pastHero = useScrolledPast(520);
  const nearEnd = useNearBottom(650); // the final section has its own button
  const showPill = pastHero && !nearEnd;

  return (
    <div className="landing">
      {/* ---------- hero ---------- */}
      <section className="hero-landing">
        <span className="slab slab-hero" aria-hidden="true" />
        <p className="eyebrow" data-reveal>{landing.eyebrow}</p>
        <h1 className="display" data-reveal>
          <span>{landing.title[0]}</span>{" "}
          <span className="highlight">{landing.title[1]}</span>
        </h1>
        <p className="hero-lead" data-reveal>{landing.lead}</p>
        <div className="hero-actions" data-reveal>
          <a className="button lime big" href="#/check">{landing.cta} <Arrow /></a>
          <a className="button glass-button big" href="#/how">{landing.secondary}</a>
        </div>
        <p className="glass badge" data-reveal>
          <SeverityIcon severity="ok" /> {landing.badge}
        </p>
      </section>

      {/* ---------- product preview: sharpens as it scrolls in ---------- */}
      <section className="showcase-wrap">
        <div className="showcase" ref={showcase}>
          <div className="window glass">
            <div className="window-bar">
              <span /><span /><span />
            </div>
            <div className="mock">
              <div className="mock-side">
                <div className="mock-verdict">
                  <SeverityIcon severity="problem" />
                  <strong>3 problems found</strong>
                </div>
                <div className="mock-card">
                  <span className="mock-label">Not found</span>
                  <span className="mock-cite">AS 25.24.946</span>
                </div>
                <div className="mock-card">
                  <span className="mock-label">Wrong citation number</span>
                  <span className="mock-cite">Doe v. Roe, 123 P.3d 456</span>
                </div>
                <div className="mock-card">
                  <span className="mock-label">Quote doesn't match the law</span>
                  <span className="mock-cite">“… <s>may</s> <ins>shall</ins> consider …”</span>
                </div>
              </div>
              <div className="mock-paper">
                <p>Custody is decided in the best interests of the child under{" "}
                  <mark className="hl hl-problem">AS 25.24.946</mark>. The court{" "}
                  <mark className="hl hl-problem">“may consider the child's preference”</mark>{" "}
                  when the child is old enough.</p>
                <p>In <mark className="hl hl-problem">Doe v. Roe, 123 P.3d 456</mark>, the
                  supreme court held that shared custody requires parents who can cooperate.</p>
                <p className="mock-lines"><span /><span /><span /></p>
              </div>
            </div>
          </div>
        </div>
        <div className="showcase-text" data-reveal>
          <h2>{landing.showcaseTitle}</h2>
          <p>{landing.showcaseLead}</p>
        </div>
      </section>

      {/* ---------- what it catches ---------- */}
      <section className="band">
        <h2 className="section-title" data-reveal>{landing.catchesTitle}</h2>
        <div className="catches">
          {landing.catches.map((c, i) => (
            <article className="glass catch" key={c.title} data-reveal style={{ transitionDelay: `${i * 90}ms` }}>
              <span className="catch-num">0{i + 1}</span>
              <h3>{c.title}</h3>
              <p>{c.text}</p>
              <code className="catch-example">{c.example}</code>
            </article>
          ))}
        </div>
      </section>

      {/* ---------- stats on a slanted lime band ---------- */}
      <section className="stats" aria-label="Results">
        <div className="stats-inner">
          {landing.stats.map((s, i) => (
            <div className="stat" key={s.label} data-reveal style={{ transitionDelay: `${i * 90}ms` }}>
              <span className="stat-value">{s.value}</span>
              <span className="stat-label">{s.label}</span>
            </div>
          ))}
        </div>
      </section>

      {/* ---------- steps ---------- */}
      <section className="band">
        <h2 className="section-title" data-reveal>{landing.stepsTitle}</h2>
        <ol className="steps-row">
          {landing.steps.map((s, i) => (
            <li key={s.title} data-reveal style={{ transitionDelay: `${i * 90}ms` }}>
              <span className="step-num">{i + 1}</span>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* ---------- privacy ---------- */}
      <section className="band">
        <div className="glass privacy-card" data-reveal>
          <h2>{landing.privacyTitle}</h2>
          <ul>
            {landing.privacy.map((item) => (
              <li key={item}><SeverityIcon severity="ok" /> {item}</li>
            ))}
          </ul>
          <a href="#/privacy" className="text-link">Read our privacy promise <Arrow /></a>
        </div>
      </section>

      {/* ---------- final call ---------- */}
      <section className="final" data-reveal>
        <span className="slab slab-final" aria-hidden="true" />
        <h2 className="display small-display">{landing.finalTitle}</h2>
        <p className="hero-lead">{landing.finalLead}</p>
        <a className="button lime big" href="#/check">{landing.cta} <Arrow /></a>
      </section>

      {/* ---------- floating call-to-action pill ---------- */}
      <div className={`float-pill glass${showPill ? " show" : ""}`} aria-hidden={!showPill}>
        <span>{landing.pill}</span>
        <a className="button lime small-button" href="#/check" tabIndex={showPill ? 0 : -1}>
          {landing.pillCta} <Arrow />
        </a>
      </div>
    </div>
  );
}
