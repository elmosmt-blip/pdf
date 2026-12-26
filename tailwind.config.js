/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        signal: {
          400: '#6edcd8',
          500: '#53d1cc',
          600: '#3fb8b4',
        },
        ink: {
          900: '#0b1119',
          950: '#070b11',
        },
        circuit: {
          bg: '#0d1117',
          panel: '#111820',
          strong: '#10161e',
          text: '#eceae4',
          muted: '#a6b2be',
          gold: '#ddbb83',
          teal: '#53d1cc',
        },
        smt: {
          bg: '#0d1117',
          surface: '#111820',
          surfaceDeep: '#0b1119',
          border: 'rgba(146, 165, 185, 0.18)',
          signal: '#53d1cc',
          signalHover: '#3fb8b4',
          signalLight: '#6edcd8',
          violet: '#6c35de',
          gold: '#ddbb83',
          goldBright: '#e8ca96',
          green: '#4caf50',
          orange: '#ff9800',
          yellow: '#f6c343',
          red: '#f44336',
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
