"use server";
import { revalidatePath } from "next/cache";
export async function updateWatch(_:string, form:FormData){
  const address=String(form.get("address"));
  if(!/^0x[0-9a-f]{40}$/i.test(address))return "Invalid wallet address.";
  try {
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/wallet-watches/"+address,
      {method:form.get("action")==="remove"?"DELETE":"PUT",signal:AbortSignal.timeout(8000)});
    if(!res.ok)return "Could not update the watch.";
    revalidatePath("/wallets");return "Watch updated.";
  }catch{return "Wallet service unavailable."}
}
