export async function GET(_: Request, {params}:{params:Promise<{id:string;token:string}>}) {
  const {id,token}=await params;
  if(!/^\d+$/.test(id)||!/^\d+$/.test(token)) return Response.json({}, {status:400});
  try {
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/markets/"+id+"/quotes/"+token,{cache:"no-store",signal:AbortSignal.timeout(30000)});
    return Response.json(await res.json(),{status:res.status});
  } catch {return Response.json({}, {status:503})}
}
