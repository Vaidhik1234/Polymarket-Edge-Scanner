import "./globals.css";
import { ChartNoAxesColumnIncreasing } from "lucide-react";
import { Nav } from "@/components/nav";
import { Health } from "@/components/health";
export const metadata = { title: "Polymarket Edge Scanner", description: "Prediction market research workspace" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body><aside><div className="brand"><ChartNoAxesColumnIncreasing size={27}/><span>Edge Scanner<small>Polymarket</small></span></div><Nav/><div className="connection"><Health/></div></aside><main>{children}</main></body></html>;
}
