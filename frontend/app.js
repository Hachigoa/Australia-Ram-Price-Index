const cfg=window.SUPABASE_CONFIG||{};let allRows=[],generation="all";
const statusEl=document.getElementById("status");
const money=v=>v==null?"—":new Intl.NumberFormat("en-AU",{style:"currency",currency:"AUD"}).format(v);
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function setupFilters(rows){
 const cls=[...new Set(rows.map(x=>x.cas_latency).filter(x=>x!=null))].sort((a,b)=>a-b);
 const caps=[...new Set(rows.map(x=>x.capacity_gb).filter(x=>x!=null))].sort((a,b)=>a-b);
 document.getElementById("cl").innerHTML='<option value="">Any CL</option>'+cls.map(x=>`<option value="${x}">CL${x}</option>`).join("");
 document.getElementById("capacity").innerHTML='<option value="">Any capacity</option>'+caps.map(x=>`<option value="${x}">${x}GB</option>`).join("");
}
function render(){
 const q=document.getElementById("search").value.toLowerCase().trim(),cl=document.getElementById("cl").value,cap=document.getElementById("capacity").value,cond=document.getElementById("condition").value,sort=document.getElementById("sort").value;
 let rows=allRows.filter(x=>(!q||`${x.brand||""} ${x.model||""} ${x.retailer||""}`.toLowerCase().includes(q))&&
 (!generation||generation==="all"||x.generation===generation)&&(!cl||String(x.cas_latency)===cl)&&(!cap||String(x.capacity_gb)===cap)&&(!cond||x.condition===cond));
 rows.sort((a,b)=>sort==="gb"?(a.price_aud/a.capacity_gb)-(b.price_aud/b.capacity_gb):sort==="cl"?(a.cas_latency??999)-(b.cas_latency??999):sort==="speed"?(b.speed_mhz??0)-(a.speed_mhz??0):(a.price_aud??Infinity)-(b.price_aud??Infinity));
 document.getElementById("count").textContent=rows.length;document.getElementById("cheapest").textContent=rows[0]?money(rows[0].price_aud):"—";
 for(const g of ["DDR4","DDR5"]){const x=allRows.filter(r=>r.generation===g).sort((a,b)=>(a.price_aud??Infinity)-(b.price_aud??Infinity))[0];document.getElementById(g.toLowerCase()).textContent=x?money(x.price_aud):"—";}
 document.getElementById("rows").innerHTML=rows.length?rows.map(x=>`<tr><td>${esc(x.brand)} ${esc(x.model)}</td><td>${esc(x.generation)}</td><td>${x.speed_mhz?esc(x.speed_mhz)+" MT/s":"—"}</td><td>${x.cas_latency?"CL"+esc(x.cas_latency):"—"}</td><td>${esc(x.capacity_gb)}GB</td><td>${esc(x.condition)}</td><td>${x.url?`<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.retailer)}</a>`:esc(x.retailer)}</td><td>${money(x.price_aud)}</td><td>${x.capacity_gb?money(x.price_aud/x.capacity_gb):"—"}</td><td>${x.checked_at?new Date(x.checked_at).toLocaleString("en-AU"):"—"}</td></tr>`).join(""):'<tr><td colspan="10" class="empty">No matching real listings found.</td></tr>';
}
async function load(){
 if(!cfg.url||cfg.url.includes("YOUR_")||!cfg.publishableKey||cfg.publishableKey.includes("YOUR_")){statusEl.textContent="Add Supabase config";statusEl.className="status warning";return;}
 const client=window.supabase.createClient(cfg.url,cfg.publishableKey);
 const {data,error}=await client.from("current_ram_prices").select("*").order("price_aud",{ascending:true});
 if(error){statusEl.textContent="Database error";statusEl.className="status error";console.error(error);return;}
 allRows=data||[];setupFilters(allRows);render();statusEl.textContent=`${allRows.length} live listings`;statusEl.className="status ok";
}
document.querySelectorAll(".tabs button").forEach(b=>b.addEventListener("click",()=>{document.querySelectorAll(".tabs button").forEach(x=>x.classList.remove("active"));b.classList.add("active");generation=b.dataset.gen;render();}));
["search","cl","capacity","condition","sort"].forEach(id=>document.getElementById(id).addEventListener("input",render));load();
