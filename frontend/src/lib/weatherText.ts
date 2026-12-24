import type { useLang } from "./i18n";

const DETAIL: Record<string, string> = {
  heat_stress: "Up to {n}°C on {d}.",
  frost: "Down to {n}°C on {d}.",
  heavy_rain_flood: "{n} mm rain expected on {d}.",
  dry_spell: "Almost no rain for {n} days in a row.",
  high_wind: "Wind up to {n} km/h on {d}.",
  none: "No big weather risk in the coming days.",
};
export const ALERT_NAME: Record<string, string> = {
  heat_stress: "Heat stress", frost: "Frost", heavy_rain_flood: "Heavy rain",
  dry_spell: "Dry spell", high_wind: "Strong wind", none: "Weather is normal",
};

/** Rebuilds the API's English alert sentence in the farmer's language. */
export function alertDetail(a: { type: string; detail: string }, { t, day }: ReturnType<typeof useLang>) {
  const date = a.detail.match(/\d{4}-\d{2}-\d{2}/)?.[0];
  const n = a.detail.match(/-?\d+/)?.[0];
  const text = DETAIL[a.type];
  return text ? t(text, { n: n ?? "", d: date ? day(date) : "" }) : a.detail;
}
