import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#000000",
        carbon: "#191919",
        graphite: "#303030",
        slate: "#606060",
        ash: "#7b7b7b",
        fog: "#b4b4b4",
        mist: "#bfbfbf",
        bone: "#eeeeee",
        pitch: "#050505",
      },
      borderRadius: {
        card: "24px",
        btn: "10px",
      },
    },
  },
  plugins: [],
};

export default config;
