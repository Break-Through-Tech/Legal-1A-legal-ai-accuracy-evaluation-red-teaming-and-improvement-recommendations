import type { ReactNode } from "react";
import { footer, nav, SELF_HELP_NAME, SELF_HELP_URL, SITE_NAME } from "../copy";
import { useScrolledPast } from "../effects";

export function Logo() {
  return (
    <svg aria-hidden="true" viewBox="0 0 34 28" width="30" height="25" className="logo">
      <path d="M7 2h25l-5 24H2z" fill="var(--lime)" />
      <path d="M10.5 14.5l4 4 8-9" fill="none" stroke="var(--navy)" strokeWidth="3.2"
        strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Header() {
  const scrolled = useScrolledPast(12);
  return (
    <header className={`header${scrolled ? " scrolled" : ""}`}>
      <div className="header-row">
        <div className="header-pill glass">
          <a className="wordmark" href="#/">
            <Logo />
            <span>{SITE_NAME}</span>
          </a>
          <nav className="nav">
            <a href="#/how">{footer.how}</a>
            <a href="#/privacy">{footer.privacy}</a>
          </nav>
        </div>
        <a className="button lime nav-cta" href="#/check">
          {nav.cta}
          <svg aria-hidden="true" viewBox="0 0 16 16" width="14" height="14" className="arrow">
            <path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="2.2"
              strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </a>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="footer">
      <div className="footer-inner">
        <a className="wordmark" href="#/"><Logo /><span>{SITE_NAME}</span></a>
        <p>{footer.notAdvice} {footer.lawAsOf}</p>
        <p>
          <a href="#/how">{footer.how}</a> · <a href="#/privacy">{footer.privacy}</a>
        </p>
      </div>
    </footer>
  );
}

/** A page with the header and footer. `tone` picks the background. */
export function Page({ children, tone = "light" }: { children: ReactNode; tone?: "light" | "dark" }) {
  return (
    <div className={`page page-${tone}`}>
      <Backdrop />
      <Header />
      <main className="main">{children}</main>
      <Footer />
    </div>
  );
}

/** Fixed background: soft color glows behind the glass panels. */
function Backdrop() {
  return (
    <div className="backdrop" aria-hidden="true">
      <span className="glow glow-lime" />
      <span className="glow glow-teal" />
      <span className="glow glow-blue" />
    </div>
  );
}

/** A sentence that mentions the Self-Help Center, with its name linked. */
export function SelfHelp({ parts, className }: { parts: readonly [string, string] | string[]; className?: string }) {
  return (
    <p className={className}>
      {parts[0]}
      <a className="self-help-link" href={SELF_HELP_URL} target="_blank" rel="noopener noreferrer">
        {SELF_HELP_NAME}<span className="sr-only"> (opens in a new tab)</span>
      </a>
      {parts[1]}
    </p>
  );
}
