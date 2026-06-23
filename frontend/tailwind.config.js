/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#13332C",
        surface: "#F5F2EA",
        card: "#FFFFFF",
        primary: { DEFAULT: "#0E7C66", dark: "#0A5B4B", soft: "#E2F0EB", glow: "#16A085" },
        accent: { DEFAULT: "#E5683C", soft: "#FBEAE2", dark: "#C24E27" },
        muted: "#6B7B76",
        line: "#E6E0D4",
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', "system-ui", "sans-serif"],
        sans: ['"Inter"', "system-ui", "sans-serif"],
      },
      borderRadius: { xl2: "1.25rem" },
      boxShadow: {
        soft: "0 1px 2px rgba(19,51,44,0.04), 0 8px 24px -12px rgba(19,51,44,0.12)",
        lift: "0 12px 32px -12px rgba(14,124,102,0.28)",
      },
      keyframes: {
        shimmer: { "100%": { transform: "translateX(100%)" } },
        floaty: { "0%,100%": { transform: "translateY(0)" }, "50%": { transform: "translateY(-6px)" } },
      },
      animation: {
        shimmer: "shimmer 1.4s infinite",
        floaty: "floaty 6s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
