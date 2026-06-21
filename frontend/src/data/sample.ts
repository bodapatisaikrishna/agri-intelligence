// Sample series for dashboard charts that don't map to a single backend call.
// Live modules (weather, market, yield, etc.) fetch real data from the API.

export const yieldTrend = [
  { season: "2019", yield: 3.1 }, { season: "2020", yield: 3.4 },
  { season: "2021", yield: 3.2 }, { season: "2022", yield: 3.8 },
  { season: "2023", yield: 4.1 }, { season: "2024", yield: 4.3 },
];

export const rainfallForecast = [
  { day: "Mon", rain: 4 }, { day: "Tue", rain: 0 }, { day: "Wed", rain: 12 },
  { day: "Thu", rain: 2 }, { day: "Fri", rain: 0 }, { day: "Sat", rain: 8 },
  { day: "Sun", rain: 1 },
];

export const marketPriceTrend = [
  { month: "Jan", price: 19800 }, { month: "Feb", price: 20200 },
  { month: "Mar", price: 21000 }, { month: "Apr", price: 20600 },
  { month: "May", price: 21800 }, { month: "Jun", price: 22400 },
];

export const waterConsumption = [
  { week: "W1", used: 42, saved: 18 }, { week: "W2", used: 38, saved: 22 },
  { week: "W3", used: 45, saved: 15 }, { week: "W4", used: 30, saved: 30 },
];

export const recentActivities = [
  { icon: "🔬", title: "Leaf disease detected", detail: "Tomato Late Blight · 94% · severity 12%", time: "2h ago", tone: "warn" },
  { icon: "🌱", title: "Crop recommended", detail: "Rice — 90% confidence for current soil", time: "5h ago", tone: "ok" },
  { icon: "💧", title: "Irrigation alert", detail: "Field A needs 18 mm in next 2 days", time: "8h ago", tone: "info" },
  { icon: "📊", title: "Market signal", detail: "Wheat — store, +1.4% over 6 months", time: "1d ago", tone: "ok" },
];
