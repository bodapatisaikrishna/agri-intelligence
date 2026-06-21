import {
  LayoutDashboard, Satellite, Sprout, Microscope, CloudSun, Droplets,
  TrendingUp, FlaskConical, Wallet, BarChart3, Landmark, Leaf, MessagesSquare,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  path: string;
  label: string;
  icon: LucideIcon;
}

export const NAV: NavItem[] = [
  { path: "/", label: "Dashboard", icon: LayoutDashboard },
  { path: "/twin", label: "Digital Twin", icon: Satellite },
  { path: "/crop", label: "Crop Recommendation", icon: Sprout },
  { path: "/disease", label: "Leaf Disease Diagnosis", icon: Microscope },
  { path: "/weather", label: "Weather Intelligence", icon: CloudSun },
  { path: "/irrigation", label: "Smart Irrigation", icon: Droplets },
  { path: "/yield", label: "Yield Prediction", icon: TrendingUp },
  { path: "/fertilizer", label: "Fertilizer Recommendation", icon: FlaskConical },
  { path: "/profit", label: "Profit Analysis", icon: Wallet },
  { path: "/market", label: "Market Intelligence", icon: BarChart3 },
  { path: "/schemes", label: "Government Schemes", icon: Landmark },
  { path: "/sustainability", label: "Sustainability Score", icon: Leaf },
  { path: "/assistant", label: "AI Assistant", icon: MessagesSquare },
];
