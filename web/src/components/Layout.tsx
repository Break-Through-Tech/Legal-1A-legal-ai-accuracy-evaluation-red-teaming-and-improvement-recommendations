import type { ReactNode } from "react";
import { footer, quickExit, QUICK_EXIT_URL, SITE_NAME } from "../copy";

function leaveSite() {
  // replace() so Back doesn't return here.
  window.location.replace(QUICK_EXIT_URL);
}

export function Header() {
  return (
    <header className="header">
      <a className="wordmark" href="#/">
        <svg aria-hidden="true" viewBox="0 0 32 32" width="22" height="22">
          <rect width="32" height="32" rx="7" fill="currentColor" />
          <path d="M9 16.5l4.5 4.5L23 11.5" fill="none" stroke="#fff" strokeWidth="3"
            strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        {SITE_NAME}
      </a>
      <nav className="nav">
        <a href="#/how">{footer.how}</a>
        <a href="#/privacy">{footer.privacy}</a>
        <button type="button" className="exit" onClick={leaveSite} title={quickExit.hint}>
          {quickExit.label}
        </button>
      </nav>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="footer">
      <p>{footer.notAdvice} {footer.lawAsOf}</p>
      <p>
        <a href="#/how">{footer.how}</a> · <a href="#/privacy">{footer.privacy}</a>
      </p>
    </footer>
  );
}

export function Page({ children }: { children: ReactNode }) {
  return (
    <>
      <Header />
      <main className="main">{children}</main>
      <Footer />
    </>
  );
}
