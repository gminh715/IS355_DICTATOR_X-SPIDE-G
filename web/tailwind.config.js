/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#fffef8",
        ink: "#13231b",
        muted: "#55655c",
        forest: "#075e38",
        "forest-strong": "#034c2c",
        "lime-brand": "#9ad900",
        "lime-soft": "#edf8d9",
        gold: "#e5b75c",
        butter: "#ffe27a",
        "sky-soft": "#cfe8ff",
        blush: "#ffd9d2",
        danger: "#c92a2a",
      },
      fontFamily: {
        sans: [
          "Nunito",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Arial",
          "sans-serif",
        ],
        mono: [
          "JetBrains Mono",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Monaco",
          "Consolas",
          "monospace",
        ],
      },
    },
  },
  plugins: [],
};
