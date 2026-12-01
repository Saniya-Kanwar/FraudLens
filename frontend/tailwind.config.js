/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        cyber: {
          bg: '#080B09',
          secondary: '#0D120F',
          panel: '#111914',
          elevated: '#17211A',
          emerald: '#55E6A5',
          red: '#F06A6A',
          amber: '#F5B85C',
          border: '#26352D',
          text: '#E8F0EA',
          muted: '#82968B',
        },
        navy: {
          50: '#f0f4f9',
          100: '#d9e2ee',
          200: '#b8c9df',
          300: '#8ba7cb',
          400: '#5c83b3',
          500: '#3e6699',
          600: '#2f507e',
          700: '#264166',
          800: '#1e3350',
          900: '#0f1c2e',
          950: '#070d18',
        },
        slate: {
          850: '#162032',
          900: '#0f172a',
          950: '#020617',
        },
        fraud: {
          low: '#55E6A5',
          medium: '#F5B85C',
          high: '#F5B85C',
          critical: '#F06A6A',
        }
      },
      fontFamily: {
        heading: ['"Space Grotesk"', 'sans-serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'Fira Code', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
}
