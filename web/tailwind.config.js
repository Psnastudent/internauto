/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        bg:        '#FBFBFD',
        surface:   '#FFFFFF',
        ink:       '#0A0A0F',
        muted:     '#71717A',
        line:      '#E4E4E7',
        accent:    '#6366F1',
        accent2:   '#8B5CF6',
        accent3:   '#EC4899',
        success:   '#10B981',
        warn:      '#F59E0B',
        danger:    '#EF4444',
      },
      fontFamily: {
        serif: ['"DM Serif Display"', 'Georgia', 'serif'],
        sans:  ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono:  ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      letterSpacing: { tightest: '-0.05em' },
      boxShadow: {
        soft: '0 1px 2px rgba(0,0,0,0.03), 0 12px 40px -12px rgba(0,0,0,0.1)',
        glow: '0 12px 40px -8px rgba(99,102,241,0.4)',
        glow2:'0 12px 40px -8px rgba(236,72,153,0.35)',
      },
      animation: {
        'fade-up':   'fadeUp 0.8s cubic-bezier(0.16,1,0.3,1) both',
        'float':     'float 6s ease-in-out infinite',
        'spin-slow': 'spin 20s linear infinite',
      },
      keyframes: {
        fadeUp: { '0%': { opacity: 0, transform: 'translateY(20px)' }, '100%': { opacity: 1, transform: 'translateY(0)' } },
        float:  { '0%,100%': { transform: 'translateY(0)' }, '50%': { transform: 'translateY(-12px)' } },
      },
    },
  },
  plugins: [],
}
