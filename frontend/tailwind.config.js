/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        editorial: {
          primary: '#0B3D2E',   // Deep Forest Green
          secondary: '#C75B12', // Burnt Orange
          accent: '#E6D5B8',    // Warm Sand
          bg: '#F7F4ED',        // Soft Ivory
          text: '#1F1F1F',      // Charcoal
        }
      },
      borderRadius: {
        'editorial': '4px',
      }
    },
  },
  plugins: [],
}
