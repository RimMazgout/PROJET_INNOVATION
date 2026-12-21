/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Brand palette — industrial / precision feel
        primary: {
          50:  '#f0f7ff',
          100: '#e0effe',
          200: '#bae0fd',
          300: '#7cc8fb',
          400: '#36aaf5',
          500: '#0c8fe6',
          600: '#0070c4',
          700: '#0059a0',
          800: '#034c84',
          900: '#07406d',
          950: '#052948',
        },
        defect: {
          none:     '#16a34a',   // green  — OK / no defect
          minor:    '#d97706',   // amber  — minor defect
          major:    '#dc2626',   // red    — major defect
          unknown:  '#6b7280',   // gray   — model not available / uncertain
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
}
