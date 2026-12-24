import {
  House, Satellite, Sprout, Microscope, CloudSun, Droplets,
  TrendingUp, FlaskConical, Wallet, BarChart3, Landmark, Leaf, MessagesSquare,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  path: string;
  label: string;
  icon: LucideIcon;
}

// Everyday needs first.
export const NAV: NavItem[] = [
  { path: "/", label: "Home", icon: House },
  { path: "/market", label: "Mandi prices", icon: BarChart3 },
  { path: "/weather", label: "Weather", icon: CloudSun },
  { path: "/irrigation", label: "Watering", icon: Droplets },
  { path: "/fertilizer", label: "Fertilizer", icon: FlaskConical },
  { path: "/disease", label: "Leaf disease", icon: Microscope },
  { path: "/schemes", label: "Government schemes", icon: Landmark },
  { path: "/profit", label: "Profit", icon: Wallet },
  { path: "/assistant", label: "Ask a question", icon: MessagesSquare },
  { path: "/crop", label: "Which crop to grow", icon: Sprout },
  { path: "/yield", label: "Average yield", icon: TrendingUp },
  { path: "/twin", label: "Season simulator", icon: Satellite },
  { path: "/sustainability", label: "Sustainability", icon: Leaf },
];
