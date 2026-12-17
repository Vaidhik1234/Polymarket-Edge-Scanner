import Link from "next/link";
import { Card } from "@/components/ui/card";
export const dynamic = "force-dynamic";
type Market = { id: string; question: string; event: string; status: string; deadline: string | null };
export default async function Markets({searchParams}: {searchParams: Promise<Record<string,string | string[] | undefined>>}) {
  const raw = await searchParams;
  const params = new URLSearchParams();
  for (const key of ["q","status","sort","offset"]) {
    const value = raw[key];
    if (typeof value === "string" && value) params.set(key,value);
  }
  let result: {items: Market[]; has_more:boolean} | undefined;
  try {
    const res = await fetch((process.env.API_BASE_URL || "http://127.0.0.1:8000") + "/markets?" + params, {cache:"no-store",signal:AbortSignal.timeout(6000)});
    if (res.ok) result = await res.json();
  } catch {}
  const next = new URLSearchParams(params);
  next.set("offset", String(Number(params.get("offset") || 0) + 50));
  return <><header><h1>Markets</h1></header><form className="flex flex-wrap gap-3 mb-5" action="/markets">
    <input className="border rounded px-3" aria-label="Search questions" name="q" defaultValue={params.get("q") || ""} placeholder="Search questions"/>
    <select aria-label="Market status" name="status" defaultValue={params.get("status") || ""}><option value="">All statuses</option><option>active</option><option>closed</option><option>inactive</option></select>
    <select aria-label="Sort by" name="sort" defaultValue={params.get("sort") || "question"}><option value="question">Question A–Z</option><option value="deadline">Earliest deadline</option></select><button className="border rounded px-3 py-1">Apply</button>
    </form><Card>{!result ? <p>Market data is unavailable. Reload to retry.</p> : result.items.length === 0 ? <p>No collected markets match these filters.</p> : <div className="table-scroll"><table className="market-table"><thead><tr><th>Market / event</th><th>Status</th><th>Deadline · UTC</th></tr></thead><tbody>{result.items.map(m=><tr key={m.id}><td><Link href={"/markets/"+m.id}>{m.question}</Link><small>{m.event}</small></td><td>{m.status}</td><td>{m.deadline?new Date(m.deadline).toISOString().slice(0,10):"—"}</td></tr>)}</tbody></table></div>}{result?.has_more && <Link href={"/markets?"+next}>Next page</Link>}</Card></>;
}
