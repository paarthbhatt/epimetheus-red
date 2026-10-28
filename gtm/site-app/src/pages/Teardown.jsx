import { useEffect, useState } from 'react';
import Layout from '../site/Layout.jsx';
import CtaBand from '../site/CtaBand.jsx';
import { TEARDOWN } from '../content.js';
import { href } from '../site/links.js';

// Rendered at build time from the repo doc itself (see markdownArticle in vite.config.js).
import article from '../content/demo-teardown.md?article';

function useActiveHeading(ids) {
  const [active, setActive] = useState(ids[0]);
  useEffect(() => {
    const io = new IntersectionObserver(
      (entries) => {
        const hit = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
        if (hit) setActive(hit.target.id);
      },
      { rootMargin: '-15% 0px -70% 0px' },
    );
    ids.forEach((id) => {
      const el = document.getElementById(id);
      if (el) io.observe(el);
    });
    return () => io.disconnect();
  }, [ids]);
  return active;
}

export default function Teardown() {
  const t = TEARDOWN;
  const active = useActiveHeading(article.toc.map((h) => h.id));
  return (
    <Layout>
      <article className="article" aria-labelledby="page-title">
        <header className="article-head">
          <div className="wrap">
            <p className="eyebrow">
              <a href={href('research/')} className="crumb">
                Research
              </a>
              <span aria-hidden="true">/</span> {t.id}
            </p>
            <h1 id="page-title" dangerouslySetInnerHTML={{ __html: article.title }} />
            <dl className="article-meta">
              <div>
                <dt className="mono">Material</dt>
                <dd>
                  <span className="sev sev-info mono">{t.severity}</span>
                </dd>
              </div>
              <div>
                <dt className="mono">Class</dt>
                <dd className="mono">{t.cls.join(' / ')}</dd>
              </div>
              <div>
                <dt className="mono">Engines</dt>
                <dd className="mono">{t.engines.join(', ')}</dd>
              </div>
              <div>
                <dt className="mono">Status</dt>
                <dd className="mono">
                  {t.status}
                </dd>
              </div>
            </dl>
            <p className="fine article-note">
              Historical demonstration, not a customer assessment or current verified-fix proof. Target: {t.target}.
              Direct HTTP notes do not prove a real model called a tool; legacy report and Trust Center metrics are withheld.
            </p>
          </div>
        </header>
        <div className="wrap article-grid">
          <nav className="toc" aria-label="On this page">
            <p className="mono faint">On this page</p>
            <ol>
              {article.toc.map((h) => (
                <li key={h.id}>
                  <a href={`#${h.id}`} aria-current={active === h.id ? 'true' : undefined}>
                    {h.text}
                  </a>
                </li>
              ))}
            </ol>
          </nav>
          <div className="prose" dangerouslySetInnerHTML={{ __html: article.html }} />
        </div>
      </article>
      <CtaBand title="Agree a current, evidence-bound assessment scope." />
    </Layout>
  );
}
