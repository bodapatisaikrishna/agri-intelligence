import { createContext, useContext, useState, type ReactNode } from "react";
import { api } from "./api";
import { useLoad } from "./useLoad";

export interface Farm {
  state: string; district: string; lat: number; lon: number; crop: string; acres: number;
}
export interface Crop {
  id: string; name: string; module_crop: string; msp: string | null; world_commodity: string | null;
}
export interface Reference {
  states: Record<string, { name: string; lat: number; lon: number }[]>;
  crops: Crop[];
  season: "kharif" | "rabi" | "zaid";
}
interface FarmCtx {
  farm: Farm | null;
  setFarm: (f: Farm) => void;
  reference: ReturnType<typeof useLoad<Reference>>;
}

const Ctx = createContext<FarmCtx | null>(null);
const KEY = "agri-farm";

function saved(): Farm | null {
  try {
    const f = JSON.parse(localStorage.getItem(KEY) ?? "null");
    return f && f.state && f.district && f.crop && f.acres > 0 && Number.isFinite(f.lat) ? f : null;
  } catch {
    return null;
  }
}

// The farm stays on this phone (localStorage); it is only sent with a request.
export function FarmProvider({ children }: { children: ReactNode }) {
  const [farm, setState] = useState<Farm | null>(saved);
  const reference = useLoad<Reference>("reference", () => api.get("/india/reference"));
  const setFarm = (f: Farm) => { localStorage.setItem(KEY, JSON.stringify(f)); setState(f); };
  return <Ctx.Provider value={{ farm, setFarm, reference }}>{children}</Ctx.Provider>;
}

export function useFarmSetup() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useFarmSetup needs FarmProvider");
  return ctx;
}

/** For pages: Layout shows them only once the farm and reference data are ready. */
export function useFarm() {
  const { farm, reference } = useFarmSetup();
  if (!farm || !reference.data) throw new Error("useFarm used before the farm was set up");
  const crops = reference.data.crops;
  const crop = crops.find((c) => c.id === farm.crop) ?? crops[0];
  return { farm, crop, crops, season: reference.data.season };
}
