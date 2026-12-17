export async function GET(req:Request) {
  try {
    const upstream=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/updates",{cache:"no-store",signal:req.signal});
    return new Response(upstream.body,{status:upstream.status,headers:{"Content-Type":"text/event-stream","Cache-Control":"no-store"}});
  }catch{return new Response(null,{status:503})}
}
