import { notFound } from "next/navigation";
import { sections } from "@/lib/sections";
import { Card } from "@/components/ui/card";
export const dynamicParams = false;
export function generateStaticParams() { return sections.filter(([slug]) => slug !== "markets" && slug !== "watchlists" && slug !== "rules" && slug !== "clarifications" && slug !== "alerts" && slug !== "wallets" && slug !== "evidence").map(([section]) => ({ section })); }
export default async function Page({ params }: { params: Promise<{ section: string }> }) {
  const { section } = await params;
  const match = sections.find(([slug]) => slug === section);
  if (!match) notFound();
  return <><header><h1>{match[1]}</h1></header><Card><p>{match[2]}</p></Card></>;
}
