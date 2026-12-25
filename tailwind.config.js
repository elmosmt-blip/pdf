/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        smt: {
          bg: '#0b0e13',
          surface: '#11161f',
          surfaceDeep: '#0a0f17',
          border: 'rgba(148, 163, 184, 0.16)',
          signal: '#53d1cc',
          signalHover: '#3fb8b4',
          gold: '#d8b56c',
          goldBright: '#e5be73',
          green: '#3fd16a',
          lavender: '#a78bfa',
          amber: '#f0b355',
          red: '#f87171',
          text: '#edf2f7',
          muted: '#94a3b8',
        },
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', 'Inter', 'system-ui', '-apple-system', 'sans-serif'],
        serif: ['"IBM Plex Serif"', 'Georgia', 'serif'],
        mono: ['"IBM Plex Mono"', 'JetBrains Mono', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
};
