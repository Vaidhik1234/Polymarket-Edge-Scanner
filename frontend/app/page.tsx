import Link from "next/link";
import { ArrowUpRight, Radar } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Health } from "@/components/health";
export default function Overview() {
  return <><header><h1>Overview</h1><Health/></header><Card className="hero"><Radar size={64} strokeWidth={1}/><h2>Market monitor</h2><p>Browse collected markets, read their resolution rules, and inspect outcome prices.</p><Link href="/markets">View markets <ArrowUpRight size={16}/></Link></Card><div className="grid gap-4 sm:grid-cols-2 mt-4">{[["Evidence", "/evidence", "Review sources behind market assessments."], ["Clarifications", "/clarifications", "Track updates to market resolution rules."]].map(([title, href, detail]) => <Card key={href}><Link href={href}>{title}<ArrowUpRight size={16}/></Link><p>{detail}</p></Card>)}</div></>;
}
