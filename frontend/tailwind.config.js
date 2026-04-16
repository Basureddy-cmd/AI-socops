/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class', // Enable class-based dark mode
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Microsoft Fluent Design Colors
        primary: '#0078d4', // Microsoft Blue
        'primary-dark': '#106ebe',
        'primary-light': '#2b88d8',
        secondary: '#737373',
        success: '#107c10', // Microsoft Green
        warning: '#ffb900', // Microsoft Yellow
        danger: '#d13438', // Microsoft Red
        
        // Microsoft Background Colors
        dark: '#1b1a19', // Microsoft Dark Background
        'dark-light': '#252423',
        'dark-lighter': '#323130',
        
        // Microsoft Accent Colors
        'ms-purple': '#5c2d91',
        'ms-teal': '#008272',
        'ms-orange': '#d83b01',
        'ms-pink': '#e3008c',
        
        // Neutral Colors (Microsoft Fluent)
        'neutral-dark': '#201f1e',
        'neutral-primary': '#323130',
        'neutral-secondary': '#605e5c',
        'neutral-tertiary': '#a19f9d',
        'neutral-light': '#edebe9',
        'neutral-lighter': '#f3f2f1',
        'neutral-white': '#ffffff',
      },
      fontFamily: {
        sans: ['Segoe UI', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
      },
      boxShadow: {
        'ms-depth-4': '0 1.6px 3.6px 0 rgba(0,0,0,.132), 0 0.3px 0.9px 0 rgba(0,0,0,.108)',
        'ms-depth-8': '0 3.2px 7.2px 0 rgba(0,0,0,.132), 0 0.6px 1.8px 0 rgba(0,0,0,.108)',
        'ms-depth-16': '0 6.4px 14.4px 0 rgba(0,0,0,.132), 0 1.2px 3.6px 0 rgba(0,0,0,.108)',
        'ms-depth-64': '0 25.6px 57.6px 0 rgba(0,0,0,.22), 0 4.8px 14.4px 0 rgba(0,0,0,.18)',
      },
      borderRadius: {
        'ms': '2px', // Microsoft standard border radius
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-in-out',
        'slide-in': 'slideIn 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideIn: {
          '0%': { transform: 'translateY(-10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
      },
    },
  },
  plugins: [],
}
