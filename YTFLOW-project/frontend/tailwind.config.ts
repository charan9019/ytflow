import type { Config } from 'tailwindcss';
export default { content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}'], theme: { extend: { colors: { ink: '#090909', panel: '#121212', line: '#262626', accent: '#ef3434' } } }, plugins: [] } satisfies Config;
