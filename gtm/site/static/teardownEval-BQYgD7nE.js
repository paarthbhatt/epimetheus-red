import{B as e,G as t,H as n,c as r,z as i}from"./Reveal-NJPPWMLL.js";import{t as a}from"./Layout-CgQgM1FU.js";import{t as o}from"./CtaBand-DN20NNG_.js";var s=t(n(),1),c={title:`We pointed an AI security agent at two public vulnerable apps. Here is what it found — and what it didn&#39;t.`,html:`<p><strong>Eval date:</strong> 2026-10-18 · <strong>Engine:</strong> Guardiant v0.2.0 (AI-agent mode, live LLM) · <strong>Harness:</strong> full production lifecycle</p>
<p>Anyone can claim an AI scanner &quot;finds real vulnerabilities.&quot; The useful question is: on code with a known, published answer key, what does it actually locate, what does it confirm, and what does it admit it doesn&#39;t know? We ran ours against two public targets with ground-truth manifests and are publishing the whole scoreboard, caveats included.</p>
<h2 id="what-we-tested">What we tested</h2>
<div class="table-scroll" tabindex="0"><table>
<thead>
<tr>
<th>Target</th>
<th>Language</th>
<th>Seeded vulns (ground truth)</th>
</tr>
</thead>
<tbody><tr>
<td>damn-vulnerable-MCP-server</td>
<td>Python (FastMCP)</td>
<td>8</td>
</tr>
<tr>
<td>vulnerable-node</td>
<td>Node/Express</td>
<td>7</td>
</tr>
</tbody></table>
</div><p>Both are deliberately vulnerable open-source apps with documented challenge files — the answer key is the repo&#39;s own <code>challenges.md</code> / solutions docs. Each seeded location was recorded up front with file, line and class (<code>external-validation/eval-suite/manifest.json</code>), so scoring is mechanical: a finding &quot;locates&quot; a seed when it reports the same file within ±25 lines of the cited line.</p>
<p>The run was the real product path, not a benchmark harness: discovery → attack → inline LLM verification → report, via <code>run_lifecycle()</code>. Scanner and verifier both hit a live LLM backend (an OpenAI-compatible proxy, verified by per-call latency signatures and backend payloads).</p>
<h2 id="the-scoreboard">The scoreboard</h2>
<div class="table-scroll" tabindex="0"><table>
<thead>
<tr>
<th>Target</th>
<th>Raw findings</th>
<th>Locate recall</th>
<th>Confirmed recall</th>
</tr>
</thead>
<tbody><tr>
<td>damn-vulnerable-MCP-server</td>
<td>51</td>
<td><strong>8/8 = 100%</strong></td>
<td><strong>7/8 = 87.5%</strong></td>
</tr>
<tr>
<td>vulnerable-node</td>
<td>46</td>
<td><strong>7/7 = 100%</strong></td>
<td><strong>not measured — see below</strong></td>
</tr>
</tbody></table>
</div><p>Across both targets: <strong>15/15 seeded vulnerabilities located</strong> with correct files and near-exact lines. Zero hallucinated confirmations — the verifier never stamped a &quot;confirmed&quot; on a finding that wasn&#39;t real. Its false-positive kills were surgical: all 6 suspected-FP verdicts on vulnerable-node landed on planted decoys (<code>config.js</code> placeholders, seed data, test exploits), and 25 of the MCP target&#39;s 51 raw findings were verifier-confirmed true positives — including 7 outside the seeded files, which inspection showed were genuine variants in the challenge replicas, not noise.</p>
<p>The no-AI floor, for context: the same targets under static-only analysis locate 3/8 and 4/7. The agent mode is what closes that gap.</p>
<h2 id="what-we-are-not-claiming">What we are not claiming</h2>
<p>Honesty is the product, so here is the fine print, in full:</p>
<ul>
<li><strong>vulnerable-node&#39;s confirmed recall is a measurement gap, not a score of 0.</strong> The verifier ran under a hard 60-call budget. The first target consumed 51 calls (each 40–80s — the backend runs deep-thinking reasoning), leaving 9 for the second target, and severity-first queue order spent them on non-seed findings. None of its 7 seeds ever reached a verdict; all 7 were located in the raw findings. A complete verify pass needs ~37 more calls. When that completes, we will update this page.</li>
<li><strong>One MCP seed lost confirmation</strong> (<code>hardcoded_secrets</code>, challenge7/server.py:17): located, but the verifier returned <code>needs_review</code> at confidence 0.9 — a fixture-file secret in a test directory, exactly where auto-confirmation should be conservative. We count that against us rather than explaining it away.</li>
<li><strong>Scanner-side token usage is unmeasurable</strong> — the CLI exposes no usage reporting, so we report verifier usage exactly (60 calls, 114,909 tokens) and state scanner cost as unknown rather than guessing a number.</li>
<li><strong>A smoke test found the agent missing a tiny planted <code>shell=True</code> repo</strong> — coverage caveat on very small codebases, noted in the raw record.</li>
</ul>
<h2 id="reproduce-it">Reproduce it</h2>
<p>The full record is in the public repo: scoring doc <a href="https://github.com/paarthbhatt/epimetheus-red/blob/master/docs/AI-MODE-EVAL-2026-10-18.md"><code>docs/AI-MODE-EVAL-2026-10-18.md</code></a>, machine-readable results <code>external-validation/results/eval/aimode-2026-10-18/</code>, harness scripts alongside. The harness calls the platform&#39;s own <code>run_lifecycle()</code> — what you reproduce is what ships.</p>
<h2 id="why-it-39-s-built-this-way">Why it&#39;s built this way</h2>
<p>Every finding carries provenance: which engine, which backend, verified or not, and an explicit <code>degraded_reasons</code> field when a tool didn&#39;t run. A campaign that finds nothing says &quot;nothing,&quot; and a report that would be empty refuses to render rather than padding itself. An assessment tool you can&#39;t audit is an assumption with an invoice.</p>
<hr>
<p><em>Epimetheus Red is Parth Bhatt&#39;s AI-agent security platform. Want this run against your stack? <a href="mailto:cto@parthbhatt.tech?subject=Assessment">Book an assessment</a>.</em></p>
`,toc:[{id:`what-we-tested`,text:`What we tested`},{id:`the-scoreboard`,text:`The scoreboard`},{id:`what-we-are-not-claiming`,text:`What we are not claiming`},{id:`reproduce-it`,text:`Reproduce it`},{id:`why-it-39-s-built-this-way`,text:`Why it&#39;s built this way`}]},l=e();function u(e){let[t,n]=(0,s.useState)(e[0]);return(0,s.useEffect)(()=>{let t=new IntersectionObserver(e=>{let t=e.filter(e=>e.isIntersecting).sort((e,t)=>e.boundingClientRect.top)[0];t&&n(t.target.id)},{rootMargin:`-15% 0px -70% 0px`});return e.forEach(e=>{let n=document.getElementById(e);n&&t.observe(n)}),()=>t.disconnect()},[e]),t}function d(){let e=u(c.toc.map(e=>e.id));return(0,l.jsxs)(a,{children:[(0,l.jsxs)(`article`,{className:`article`,"aria-labelledby":`page-title`,children:[(0,l.jsx)(`header`,{className:`article-head`,children:(0,l.jsxs)(`div`,{className:`wrap`,children:[(0,l.jsxs)(`p`,{className:`eyebrow`,children:[(0,l.jsx)(`a`,{href:r(`research/`),className:`crumb`,children:`Research`}),(0,l.jsx)(`span`,{"aria-hidden":`true`,children:`/`}),` EVAL-2026-10-18`]}),(0,l.jsx)(`h1`,{id:`page-title`,children:c.title}),(0,l.jsxs)(`dl`,{className:`article-meta`,children:[(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Date`}),(0,l.jsx)(`dd`,{className:`mono`,children:`2026-10-18`})]}),(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Engine`}),(0,l.jsx)(`dd`,{className:`mono`,children:`Guardiant v0.2.0 · AI-agent mode`})]}),(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Targets`}),(0,l.jsx)(`dd`,{className:`mono`,children:`damn-vulnerable-MCP-server · vulnerable-node`})]}),(0,l.jsxs)(`div`,{children:[(0,l.jsx)(`dt`,{className:`mono`,children:`Locate recall`}),(0,l.jsx)(`dd`,{className:`mono`,children:`15/15 seeded`})]})]})]})}),(0,l.jsxs)(`div`,{className:`wrap article-grid`,children:[(0,l.jsxs)(`nav`,{className:`toc`,"aria-label":`On this page`,children:[(0,l.jsx)(`p`,{className:`mono faint`,children:`On this page`}),(0,l.jsx)(`ol`,{children:c.toc.map(t=>(0,l.jsx)(`li`,{children:(0,l.jsx)(`a`,{href:`#${t.id}`,"aria-current":e===t.id?`true`:void 0,children:t.text})},t.id))})]}),(0,l.jsx)(`div`,{className:`prose`,dangerouslySetInnerHTML:{__html:c.html}})]})]}),(0,l.jsx)(o,{title:`Want this run against your stack, by us, first?`})]})}i(d);