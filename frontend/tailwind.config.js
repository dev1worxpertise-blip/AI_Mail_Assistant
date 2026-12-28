/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Montserrat', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      colors: {
        wx: {
          red: '#e92435',
          redBright: '#fb0425',
          redDark: '#dd1f36',
          redDeep: '#b91828',
          purple: '#9744cc',
          purpleLight: '#a256d2',
          purpleDark: '#6b39bd',
          charcoal: '#4d504d',
          charcoalDeep: '#2e302f',
          charcoalMuted: '#666d6b',
          ink: '#00150e',
          bg: '#f3f3f4',
          border: '#e2e2e4',
        },
        // Map indigo utility classes across all pages to Worxpertise Crimson brand scale
        indigo: {
          50: '#fff2f3',
          100: '#ffe1e4',
          200: '#ffc7cd',
          300: '#ff9ea8',
          400: '#f56272',
          500: '#ea2135',
          600: '#e92435',
          700: '#dd1f36',
          800: '#b4192b',
          900: '#911927',
          950: '#4e0810',
        },
      },
      boxShadow: {
        wx: '0 4px 20px -2px rgba(77, 80, 77, 0.08), 0 2px 6px -1px rgba(0, 0, 0, 0.04)',
        wxHover: '0 10px 28px -4px rgba(233, 36, 53, 0.14), 0 4px 10px -2px rgba(0, 0, 0, 0.06)',
      },
    },
  },
  plugins: [],
};
