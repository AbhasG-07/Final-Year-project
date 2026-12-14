/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F7F3EB",
        surface: "#FFFDF9",
        ink: "#26241F",
        graphite: "#3A3731",
        muted: "#6F6A60",
        faint: "#9A958A",
        line: "#E4DDD0",
        lilac: "#8B7BB8",
        "lilac-deep": "#6F5F99",
        "lilac-soft": "#EFEAF7",
        "lilac-mist": "#F6F2FB",
        wheat: "#C9B99A",
        olive: "#6F7A59",
        rust: "#A5643F",
        "rust-soft": "#F7E9DF",
        "olive-soft": "#EEF0E4",
      },
      fontFamily: {
        sans: ['"Manrope Variable"', "Manrope", "system-ui", "sans-serif"],
        display: ['"Newsreader Variable"', "Newsreader", "Georgia", "serif"],
      },
      boxShadow: {
        card: "0 1px 0 rgba(38,36,31,0.04), 0 12px 30px -24px rgba(38,36,31,0.35)",
        lift: "0 2px 0 rgba(38,36,31,0.04), 0 24px 50px -30px rgba(38,36,31,0.45)",
      },
      borderRadius: {
        card: "14px",
      },
    },
  },
  plugins: [],
};
