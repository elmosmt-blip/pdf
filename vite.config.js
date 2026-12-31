import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REELS_MASTERS_DIR = path.resolve(__dirname, 'demos/ALL_REELS/01_Reels_9x16_Masters');
const REELS_SHORTS_DIR = path.resolve(__dirname, 'demos/ALL_REELS/02_Shorts_60s');

/**
 * Local HD MP4 streaming middleware with HTTP 206 Byte-Range support for Case Lab Video Player.
 * Enables instant millisecond-accurate chapter seeking inside the browser Workbench during dev/preview.
 * Production deployments automatically fall back to Google Drive / YouTube embedded players.
 */
function caseLabVideoMiddlewarePlugin() {
  const handler = (req, res, next) => {
    const rawUrl = (req.url || '').split('?')[0];
    if (!rawUrl.startsWith('/media/cases/')) return next();

    const rel = decodeURIComponent(rawUrl.slice('/media/cases/'.length));
    // Strict security check: single filename, .mp4 only, zero traversal
    if (!rel || rel.includes('/') || rel.includes('\\') || rel.includes('..') || !rel.endsWith('.mp4')) {
      res.statusCode = 403;
      res.end('Forbidden');
      return;
    }

    let filePath = path.join(REELS_MASTERS_DIR, rel);
    if (!fs.existsSync(filePath)) {
      filePath = path.join(REELS_SHORTS_DIR, rel);
    }
    if (!fs.existsSync(filePath)) {
      res.statusCode = 404;
      res.end('Not Found');
      return;
    }

    const stat = fs.statSync(filePath);
    const total = stat.size;
    const range = req.headers.range;

    res.setHeader('Content-Type', 'video/mp4');
    res.setHeader('Accept-Ranges', 'bytes');
    res.setHeader('Cache-Control', 'public, max-age=3600');

    if (range) {
      const m = /^bytes=(\d*)-(\d*)$/.exec(range);
      if (!m) {
        res.statusCode = 416;
        res.setHeader('Content-Range', `bytes */${total}`);
        res.end();
        return;
      }
      const start = m[1] ? Number(m[1]) : 0;
      const end = m[2] ? Math.min(Number(m[2]), total - 1) : total - 1;
      if (start >= total || start > end) {
        res.statusCode = 416;
        res.setHeader('Content-Range', `bytes */${total}`);
        res.end();
        return;
      }
      res.statusCode = 206;
      res.setHeader('Content-Range', `bytes ${start}-${end}/${total}`);
      res.setHeader('Content-Length', String(end - start + 1));
      fs.createReadStream(filePath, { start, end }).pipe(res);
      return;
    }

    res.statusCode = 200;
    res.setHeader('Content-Length', String(total));
    fs.createReadStream(filePath).pipe(res);
  };

  return {
    name: 'case-lab-video-stream',
    configureServer(server) {
      server.middlewares.use(handler);
    },
    configurePreviewServer(server) {
      server.middlewares.use(handler);
    },
  };
}

export default defineConfig({
  plugins: [react(), caseLabVideoMiddlewarePlugin()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: false,
    allowedHosts: true,
    cors: true,
    headers: {
      'Cache-Control': 'no-store, no-cache, must-revalidate',
      Pragma: 'no-cache',
    },
  },
  preview: {
    host: '0.0.0.0',
    port: 4173,
    allowedHosts: true,
  },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 700,
    rollupOptions: {
      output: {
        manualChunks: {
          three: ['three'],
          recharts: ['recharts'],
        },
      },
    },
  },
});
