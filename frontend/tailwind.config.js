/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"]
      },
      colors: {
        ink: "#101820",
        mist: "#f5f7fb",
        teal: "#0f9f8c",
        amber: "#f7b733",
        coral: "#ef5b5b",
        steel: "#526172",
        cobalt: "#2865d8"
      },
      boxShadow: {
        soft: "0 18px 50px rgba(16, 24, 32, 0.10)"
      }
    }
  },
  plugins: []
};

