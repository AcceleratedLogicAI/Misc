// Humanity's Last Exam (HLE) — publicly reported scores, Jan -> Nov 2025.
// Scores are percentages. "tools: true" means the lab reported the run with
// search / code execution; otherwise it is the no-tool number.
// Numbers are as published by the labs / the HLE paper, rounded to 0.1.
window.HLE_DATA = {
  exam: {
    name: "Humanity's Last Exam",
    released: "2025-01-23",
    questions: 2500,
    subjects: "100+",
    note: "Closed-book, expert-written questions. Designed to be the last exam a model can ace."
  },
  // date drives when the bar appears + the on-screen clock.
  scores: [
    { date: "2025-01-23", model: "GPT-4o",              lab: "OpenAI",    score: 2.7,  tools: false, source: "HLE paper (Jan 2025)" },
    { date: "2025-01-23", model: "DeepSeek-R1",         lab: "DeepSeek",  score: 8.5,  tools: false, source: "HLE paper / DeepSeek" },
    { date: "2025-01-31", model: "o1",                  lab: "OpenAI",    score: 9.1,  tools: false, source: "HLE paper (Jan 2025)" },
    { date: "2025-03-25", model: "Gemini 2.5 Pro",      lab: "Google",    score: 18.8, tools: false, source: "Google DeepMind (Mar 2025)" },
    { date: "2025-04-16", model: "o3",                  lab: "OpenAI",    score: 20.3, tools: false, source: "OpenAI (Apr 2025)" },
    { date: "2025-08-07", model: "GPT-5",               lab: "OpenAI",    score: 25.0, tools: false, source: "OpenAI (Aug 2025)" },
    { date: "2025-08-07", model: "GPT-5 Pro",           lab: "OpenAI",    score: 42.0, tools: false, source: "OpenAI (Aug 2025)" },
    { date: "2025-08-14", model: "Gemini 2.5 Deep Think", lab: "Google",  score: 34.1, tools: false, source: "Google DeepMind (Aug 2025)" },
    { date: "2025-11-18", model: "Gemini 3 Pro",        lab: "Google",    score: 37.5, tools: false, source: "Google DeepMind (Nov 2025)" },
    { date: "2025-11-18", model: "Gemini 3 Pro + Search", lab: "Google",  score: 45.8, tools: true,  source: "Google DeepMind (Nov 2025)" },
    { date: "2025-11-20", model: "Kimi K2 Thinking",    lab: "Moonshot",  score: 44.9, tools: true,  source: "Moonshot AI (Nov 2025, self-reported)" }
  ],
  colors: {
    OpenAI:   "#19c37d",
    Google:   "#4c8dff",
    Anthropic:"#e8845a",
    DeepSeek: "#8b6cf0",
    Moonshot: "#ff5fa2",
    other:    "#9aa4b2"
  }
};
