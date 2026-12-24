// The API works in hectares and tonnes; farmers see acres and quintals.
export const ACRES_PER_HA = 2.471;
export const toHa = (acres: number) => acres / ACRES_PER_HA;
export const perAcre = (perHa: number) => perHa / ACRES_PER_HA;
export const quintalsPerAcre = (tPerHa: number) => (tPerHa * 10) / ACRES_PER_HA;
export const tonnesPerHa = (qPerAcre: number) => (qPerAcre * ACRES_PER_HA) / 10;
export const inr = (n: number) => (n < 0 ? "−₹" : "₹") + Math.abs(Math.round(n)).toLocaleString("en-IN");
