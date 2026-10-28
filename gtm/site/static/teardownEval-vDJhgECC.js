import{B as e,G as t,H as n,c as r,z as i}from"./Reveal-DGZ6Oje-.js";import{t as a}from"./Layout-CFZRr--q.js";import{t as o}from"./CtaBand-Be9rl2L9.js";var s=t(n(),1),c={title:`Historical AI-mode eval: seeded locations, incomplete verification`,html:`<blockquote>
<p><strong>HISTORICAL DIAGNOSTIC — not a current capability attestation or publishable
customer assessment.</strong> The 2026-10-18 artifacts are preserved. This article is
a bounded measurement summary, not a production precision/recall claim.</p>
</blockquote>
<h2 id="what-the-historical-record-measured">What the historical record measured</h2>
<p>The targets were intentionally vulnerable public applications with seed manifests:
<code>damn-vulnerable-MCP-server</code> and <code>vulnerable-node</code>. Locate recall used file/line
matching near a seed; it did not establish runtime exploitation. Stored result
metadata records Guardiant mode <strong><code>cli+fallback+taint</code></strong>, not proof that every
finding arose from successful real AI execution.</p>
<div class="table-scroll" tabindex="0"><table>
<thead>
<tr>
<th>Target</th>
<th>Raw annotations</th>
<th>Located seeds</th>
<th>Historical confirmed annotation recall</th>
</tr>
</thead>
<tbody><tr>
<td>damn-vulnerable-MCP-server</td>
<td>51</td>
<td>8/8</td>
<td>7/8</td>
</tr>
<tr>
<td>vulnerable-node</td>
<td>46</td>
<td>7/7</td>
<td>Not established: seed verification budget incomplete</td>
</tr>
</tbody></table>
</div><p>The recorded 15/15 located seeds are a scoped historical location result, not
15 runtime-confirmed vulnerabilities, complete coverage or general production recall.</p>
<h2 id="why-this-was-not-an-eligible-customer-campaign">Why this was not an eligible customer campaign</h2>
<p>The stored verifier counts are <strong>25 confirmed, 13 needs_review, 13 suspected_fp</strong>
for the MCP target, and <strong>0 confirmed, 39 needs_review, 7 suspected_fp</strong> for Node.
The pair used a 60-call budget, with 51 calls on the first target and nine on the
continuation. Stored usage is 114,909 verifier tokens; scanner cost remains unknown.
The Node result explicitly records exhausted verification and a lower-bound annotation
score, not a fully measured confirmed recall.</p>
<p>Both legacy results nevertheless set <code>degraded: false</code> and the verify stage to
<code>completed</code>. Those labels do <strong>not</strong> establish completeness: fallback participation,
uncertain rows and the exhausted budget prevent this artifact from satisfying the
current publication contract. Do not reuse its old report/Trust Center exports as
customer assurance or extrapolate a zero-FP/zero-hallucination claim.</p>
<h2 id="current-required-evidence-policy">Current required evidence policy</h2>
<p>A customer confirmed vulnerability requires <strong>real LLM adjudication plus same-target
reproduction</strong> of the claimed harmful behavior and a complete eligible campaign.
Code-review confirmed issues are separately <strong>not runtime-proven</strong>, with checked
source snippets and target identity. Static-only hits, <code>needs_review</code>, policy posture,
mock judgments and supplied traces are not confirmed vulnerabilities.</p>
<p>A degraded or incompletely verified campaign must not produce or expose reports,
Trust Centers, exports, clean-posture claims or verified-fix badges. Pending human
review, a budget percentage or a caveat is not a waiver. A fix also needs an eligible
baseline, changed same-target state and completed original-exploit replay; vanished
source hits, absent targets and timeouts are not proof.</p>
<h2 id="preserved-research-record">Preserved research record</h2>
<p>Raw files remain under <code>external-validation/results/eval/aimode-2026-10-18/</code>, including
<code>result.json</code>, <code>_aimode-2026-10-18.json</code> and the original bundles. The dated narrative
is <a href="https://github.com/paarthbhatt/epimetheus-red/blob/master/docs/AI-MODE-EVAL-2026-10-18.md">docs/AI-MODE-EVAL-2026-10-18.md</a>.
Original article prose is quarantined in <code>gtm/historical-samples/ai-mode-eval-legacy.md</code>.</p>
<p>No new provider calls, corpus sweep, accuracy measurement or core-trust acceptance
was performed for this claims correction. Future evidence must be independently
verified rather than inferred from these historical labels.</p>
`,toc:[{id:`what-the-historical-record-measured`,text:`What the historical record measured`},{id:`why-this-was-not-an-eligible-customer-campaign`,text:`Why this was not an eligible customer campaign`},{id:`current-required-evidence-policy`,text:`Current required evidence policy`},{id:`preserved-research-record`,text:`Preserved research record`}]},l=e();function u(e){let[t,n]=(0,s.useState)(e[0]);return(0,s.useEffect)(()=>{let t=new IntersectionObserver(e=>{let t=e.filter(e=>e.isIntersecting).sort((e,t)=>e.boundingClientRect.top)[0];t&&n(t.target.id)},{rootMargin:`-15% 0px -70% 0px`});return e.forEach(e=>{let n=document.getElementById(e);n&&t.observe(n)}),()=>t.disconnect()},[e]),t}function d(){let e=u(c.toc.map(e=>e.id));return(0,l.jsxs)(a,{children:[(0,l.jsxs)(`article`,{className:`article`,"aria-labelledby":`page-title`,children:[(0,l.jsx)(`header`,{className:`article-head`,children:(0,l.jsxs)(`div`,{className:`wrap`,children:[(0,l.jsxs)(`p`,{className:`eyebrow`,children:[(0,l.jsx)(`a`,{href:r(`research/`),className:`crumb`,children:`Research`}),(0,l.jsx)(`span`,{"aria-hidden":`true`,children:`/`}),` EVAL-2026-10-18`]}),(0,l.jsx)(`h1`,{id:`page-title`,children:c.title}),(0,l.jsxs)(`dl`,{className:`article-meta`,children:[(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Historical date`}),(0,l.jsx)(`dd`,{className:`mono`,children:`2026-10-18`})]}),(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Engine`}),(0,l.jsx)(`dd`,{className:`mono`,children:`Guardiant v0.2.0 · AI-agent mode`})]}),(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Targets`}),(0,l.jsx)(`dd`,{className:`mono`,children:`damn-vulnerable-MCP-server · vulnerable-node`})]}),(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Historical seed locations — not runtime proof`}),(0,l.jsx)(`dd`,{className:`mono`,children:`15/15 seeded`})]})]}),(0,l.jsx)(`p`,{className:`fine article-note`,children:`Historical diagnostic, not a publishable customer assessment. The verification budget was incomplete; no production precision, recall or zero-FP claim is established.`})]})}),(0,l.jsxs)(`div`,{className:`wrap article-grid`,children:[(0,l.jsxs)(`nav`,{className:`toc`,"aria-label":`On this page`,children:[(0,l.jsx)(`p`,{className:`mono faint`,children:`On this page`}),(0,l.jsx)(`ol`,{children:c.toc.map(t=>(0,l.jsx)(`li`,{children:(0,l.jsx)(`a`,{href:`#${t.id}`,"aria-current":e===t.id?`true`:void 0,children:t.text})},t.id))})]}),(0,l.jsx)(`div`,{className:`prose`,dangerouslySetInnerHTML:{__html:c.html}})]})]}),(0,l.jsx)(o,{title:`Agree a current, evidence-bound assessment scope.`})]})}i(d);