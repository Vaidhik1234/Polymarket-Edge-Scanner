import "./globals.css";
import { Radar } from "lucide-react";
import { Nav } from "@/components/nav";
export const metadata = { title: "Polymarket Edge Scanner", description: "Prediction market research workspace" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body><aside><div className="brand"><Radar size={28}/><span>Polymarket<br/>Edge Scanner</span></div><Nav/></aside><main>{children}</main></body></html>;
}
