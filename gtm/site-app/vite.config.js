import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { readFileSync, rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { marked } from 'marked';

// Builds straight into gtm/site/ so the static site stays deployable as-is.
// emptyOutDir is off because gtm/site/ also holds sample-report.html and its
// assets/style.css (owned by the report surface). We only own the page HTML,
// static/ (hashed bundles), brand/ and the page directories below.
const outDir = fileURLToPath(new URL('../site', import.meta.url));
const here = (p) => fileURLToPath(new URL(p, import.meta.url));

// One HTML entry per page: real URLs, crawlable, deployable on any static host.
// Shared code (React, layout, fonts) lands in common chunks.
export const PAGES = {
  home: 'index.html',
  platform: 'platform/index.html',
  how: 'how-it-works/index.html',
  research: 'research/index.html',
  teardown: 'research/supportbot-teardown/index.html',
  teardownEval: 'research/guardiant-ai-mode-eval/index.html',
  assessment: 'assessment/index.html',
  about: 'about/index.html',
};
const OWNED_DIRS = ['static', 'brand', 'platform', 'how-it-works', 'research', 'assessment', 'about'];

const cleanOwnedOutput = () => ({
  name: 'clean-owned-output',
  apply: 'build',
  buildStart() {
    for (const dir of OWNED_DIRS) {
      rmSync(`${outDir}/${dir}`, { recursive: true, force: true });
    }
  },
});

// `import html from 'x.md?article'` renders markdown at build time, so the
// research article is the repo doc itself (gtm/content/*.md), with no parser
// shipped to the browser. Headings get ids for the table of contents.
const markdownArticle = () => ({
  name: 'markdown-article',
  enforce: 'pre',
  async resolveId(id, importer) {
    if (!id.endsWith('?article')) return null;
    const r = await this.resolve(id.slice(0, -'?article'.length), importer, { skipSelf: true });
    return r && `\0article:${r.id}`;
  },
  load(id) {
    if (!id.startsWith('\0article:')) return null;
    const file = id.slice('\0article:'.length);
    this.addWatchFile(file);
    const src = readFileSync(file, 'utf8');
    const toc = [];
    const slug = (s) => s.toLowerCase().replace(/<[^>]+>/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    const renderer = new marked.Renderer();
    let title = '';
    renderer.heading = function ({ tokens, depth }) {
      const text = this.parser.parseInline(tokens);
      if (depth === 1) {
        title = text;
        return '';
      }
      const id = slug(text);
      if (depth === 2) toc.push({ id, text: text.replace(/<[^>]+>/g, '') });
      return `<h${depth} id="${id}">${text}</h${depth}>\n`;
    };
    renderer.table = function (token) {
      return `<div class="table-scroll" tabindex="0">${marked.Renderer.prototype.table.call(this, token)}</div>`;
    };
    renderer.code = function ({ text, lang }) {
      const esc = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      const body =
        lang === 'diff'
          ? esc
              .split('\n')
              .map((l) => (l.startsWith('+') ? `<span class="d-add">${l}</span>` : l.startsWith('-') ? `<span class="d-del">${l}</span>` : l))
              .join('\n')
          : esc;
      return `<figure class="codeblock"><figcaption class="mono">${lang || 'text'}</figcaption><pre tabindex="0"><code>${body}</code></pre></figure>\n`;
    };
    const html = marked.parse(src, { renderer, gfm: true });
    return `export default ${JSON.stringify({ title, html, toc })};`;
  },
});

export default defineConfig({
  base: './',
  plugins: [react(), cleanOwnedOutput(), markdownArticle()],
  resolve: {
    // Drei and three/addons import 'three'; point them at the WebGPU build so the
    // bundle carries one renderer (WebGPURenderer, which has its own WebGL2 backend).
    alias: [{ find: /^three$/, replacement: 'three/webgpu' }],
  },
  server: {
    fs: { allow: [here('..')] },
  },
  build: {
    outDir,
    emptyOutDir: false,
    assetsDir: 'static',
    target: 'es2022',
    sourcemap: !!process.env.SOURCEMAP,
    minify: !process.env.SOURCEMAP,
    chunkSizeWarningLimit: 1600,
    rollupOptions: {
      input: Object.fromEntries(Object.entries(PAGES).map(([k, v]) => [k, here(`./${v}`)])),
      onLog(level, log, handler) {
        // R3F references THREE.WebGLRenderer for its default renderer. We always pass a
        // WebGPURenderer factory, so that branch never runs under the three/webgpu alias.
        if (log.code === 'IMPORT_IS_UNDEFINED' && log.message.includes('WebGLRenderer')) return;
        handler(level, log);
      },
    },
  },
});
