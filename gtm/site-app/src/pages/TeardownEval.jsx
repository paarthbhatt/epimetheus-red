import { useEffect, useState } from 'react';
import Layout from '../site/Layout.jsx';
import CtaBand from '../site/CtaBand.jsx';
import { href } from '../site/links.js';
// Rendered at build time from the repo doc itself (see markdownArticle in vite.config.js).
import article from '../content/ai-mode-eval.md?article';

function useActiveHeading(ids) {
  const [active, setActive] = useState(ids[0]);
  useEffect(() => {
    const io = new IntersectionObserver(
      (entries) => {
        const hit = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top)[0];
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

export default function TeardownEval() {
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
              <span aria-hidden="true">/</span> EVAL-2026-10-18
            </p>
            <h1 id="page-title">{article.title}</h1>
            <dl className="article-meta">
              <div>
                <dt className="mono">Historical date</dt>
                <dd className="mono">2026-10-18</dd>
              </div>
              <div>
                <dt className="mono">Engine</dt>
                <dd className="mono">Guardiant v0.2.0 · AI-agent mode</dd>
              </div>
              <div>
                <dt className="mono">Targets</dt>
                <dd className="mono">damn-vulnerable-MCP-server · vulnerable-node</dd>
              </div>
              <div>
                <dt className="mono">Historical seed locations — not runtime proof</dt>
                <dd className="mono">15/15 seeded</dd>
              </div>
            </dl>
            <p className="fine article-note">Historical diagnostic, not a publishable customer assessment. The verification budget was incomplete; no production precision, recall or zero-FP claim is established.</p>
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
