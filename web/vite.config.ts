import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CURATION_LOG_PATH = path.resolve(__dirname, '../data/curation_log.json');

/** Local-dev-only middleware that persists curation decisions directly to data/curation_log.json. */
function localCurationPlugin(): Plugin {
  return {
    name: 'marco-local-curation-log',
    apply: 'serve',
    configureServer(server) {
      server.middlewares.use('/__local/curation', (req, res, next) => {
        if (req.method === 'GET') {
          try {
            const content = fs.existsSync(CURATION_LOG_PATH)
              ? fs.readFileSync(CURATION_LOG_PATH, 'utf-8')
              : JSON.stringify({ updatedAt: null, entries: {} }, null, 2);
            res.setHeader('Content-Type', 'application/json');
            res.end(content);
          } catch (err) {
            res.statusCode = 500;
            res.end(JSON.stringify({ error: String(err) }));
          }
          return;
        }

        if (req.method === 'POST') {
          let body = '';
          req.on('data', (chunk) => {
            body += String(chunk);
          });
          req.on('end', () => {
            try {
              const parsed = JSON.parse(body);
              fs.mkdirSync(path.dirname(CURATION_LOG_PATH), { recursive: true });
              fs.writeFileSync(
                CURATION_LOG_PATH,
                JSON.stringify(parsed, null, 2) + '\n',
                'utf-8'
              );
              res.setHeader('Content-Type', 'application/json');
              res.end(JSON.stringify({ ok: true, path: 'data/curation_log.json' }));
            } catch (err) {
              res.statusCode = 400;
              res.end(JSON.stringify({ error: String(err) }));
            }
          });
          return;
        }

        next();
      });
    },
  };
}

// Relative base so GitHub Pages works under any /<repo-name>/ subpath or custom domain
export default defineConfig({
  base: './',
  plugins: [react(), localCurationPlugin()],
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
  },
});
