import json, os, re, time
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

UA="AU-RAM-Watch/1.0 (+https://github.com/Hachigoa/Australia-Ram-Price-Index)"
H={"User-Agent":UA,"Accept-Language":"en-AU,en;q=0.9"}
SOURCES={
 "PLE":("https://www.ple.com.au",[("https://www.ple.com.au/Categories/1188/DDR5-Desktop-Memory","DDR5"),("https://www.ple.com.au/categories/1190/ddr4-desktop-memory","DDR4")]),
 "Scorptec":("https://www.scorptec.com.au",[("https://www.scorptec.com.au/product/memory/ddr5-desktop-memory","DDR5"),("https://www.scorptec.com.au/product/memory/ddr4-desktop-memory","DDR4")]),
 "Umart":("https://www.umart.com.au",[("https://www.umart.com.au/pc-parts/computer-parts/memory-ram/ddr5-ram-660","DDR5"),("https://www.umart.com.au/pc-parts/computer-parts/memory-ram/ddr4-ram-659","DDR4")]),
 "Mwave":("https://www.mwave.com.au",[("https://www.mwave.com.au/collections/pc-ddr5","DDR5"),("https://www.mwave.com.au/collections/pc-ddr4","DDR4")]),
 "MSY":("https://www.msy.com.au",[("https://www.msy.com.au/pc-parts/computer-parts/memory-ram/ddr5-ram-660","DDR5"),("https://www.msy.com.au/pc-parts/computer-parts/memory-ram/ddr4-ram-659","DDR4")])
}
s=requests.Session(); s.headers.update(H)

def get(u):
 try:
  r=s.get(u,timeout=25)
  if r.status_code == 429:
   retry=int(r.headers.get("Retry-After","5") or 5)
   print("[WARN] 429 rate limited:",u,"retry-after",retry,"s")
   time.sleep(min(retry,20))
   return None
  r.raise_for_status(); time.sleep(.7); return r
 except Exception as e: print("[WARN]",u,e)

def clean(x): return re.sub(r"\s+"," ",x or "").strip()

def links(base,soup):
 host=urlparse(base).netloc; out=[]
 for a in soup.find_all("a",href=True):
  u=urljoin(base,a["href"]).split("#")[0]
  if urlparse(u).netloc!=host: continue
  b=(clean(a.get_text(" ",strip=True))+" "+u).lower()
  if any(x in b for x in ("ddr4","ddr5","memory","ram")) and any(x in b for x in ("/products/","/product/","/item/")): out.append(u)
 return list(dict.fromkeys(out))

def json_products(soup):
 out=[]
 for n in soup.select('script[type="application/ld+json"]'):
  try: d=json.loads(n.string or n.get_text())
  except: continue
  stack=d if isinstance(d,list) else [d]
  for x in list(stack):
   if isinstance(x,dict) and isinstance(x.get("@graph"),list): stack += x["@graph"]
  out += [x for x in stack if isinstance(x,dict) and (x.get("@type")=="Product" or "Product" in (x.get("@type") if isinstance(x.get("@type"),list) else []))]
 return out

def parse(u, category_generation=None):
 r=get(u)
 if not r:return
 soup=BeautifulSoup(r.text,"html.parser"); p=(json_products(soup) or [{}])[0]
 h=soup.find("h1"); name=clean(p.get("name") or (h.get_text(" ",strip=True) if h else ""))
 text=clean(soup.get_text(" ",strip=True)); name_blob=name.lower(); url_blob=u.lower()
 # Do not inspect the whole page to determine DDR generation: retailer navigation often mentions both DDR4 and DDR5.
 gen=None
 if re.search(r"\bddr5\b", name_blob): gen="DDR5"
 elif re.search(r"\bddr4\b", name_blob): gen="DDR4"
 elif category_generation in ("DDR4","DDR5"): gen=category_generation
 elif re.search(r"\bddr5\b", url_blob): gen="DDR5"
 elif re.search(r"\bddr4\b", url_blob): gen="DDR4"
 if gen is None:return
 if any(x in name_blob for x in ("so-dimm","sodimm","laptop memory","notebook memory")):return
 offers=p.get("offers",{}); offers=offers[0] if isinstance(offers,list) and offers else offers
 price=offers.get("price") if isinstance(offers,dict) else None
 if price is None:
  t=soup.select_one('meta[itemprop="price"],meta[property="product:price:amount"]'); price=t.get("content") if t else None
 if price is None:
  m=re.search(r'(?<!\d)\$\s*([0-9][0-9,]*(?:\.\d{1,2})?)',text); price=m.group(1) if m else None
 try: price=float(str(price).replace(",","").replace("$",""))
 except:return
 if not 10<=price<=2000:return
 m=re.search(r'(\d{1,3})\s*GB\b',name,re.I) or re.search(r'(\d{1,3})\s*GB\b',text[:5000],re.I)
 if not m:return
 cap=int(m.group(1)); m=re.search(r'\((\d+)\s*x\s*\d+\s*GB\)',name,re.I); sticks=int(m.group(1)) if m else None
 m=re.search(r'\b(\d{4,5})\s*(?:MHz|MT/s)\b',name,re.I) or re.search(r'\b(\d{4,5})\s*(?:MHz|MT/s)\b',text[:6000],re.I); speed=int(m.group(1)) if m else None
 m=re.search(r'\bCL\s*(\d{1,3})\b',name,re.I) or re.search(r'\bCL\s*(\d{1,3})\b',text[:8000],re.I); cl=int(m.group(1)) if m else None
 brand=p.get("brand"); brand=brand.get("name") if isinstance(brand,dict) else brand; brand=clean(brand) or (name.split()[0] if name else "Unknown")
 model=clean(p.get("sku") or p.get("mpn")) or name
 av=clean(offers.get("availability","") if isinstance(offers,dict) else ""); av=av.rsplit("/",1)[-1] if av else "Unknown"
 return {"brand":brand,"model":model,"generation":gen,"capacity_gb":cap,"sticks":sticks,"speed_mhz":speed,"cas_latency":cl,"price_aud":round(price,2),"condition":"New","availability":av,"url":u}

def collect():
 rows=[]
 for retailer,(site,cats) in SOURCES.items():
  seen=set(); count=0
  for cat,category_generation in cats:
   r=get(cat)
   if not r:continue
   soup=BeautifulSoup(r.text,"html.parser")
   for u in links(cat,soup):
    if u in seen or count>=120:continue
    seen.add(u); x=parse(u)
    if x:x["retailer"]=retailer; rows.append(x); count+=1; print("[OK]",retailer,x["brand"],x["model"],x["price_aud"])
  print("[SUMMARY]",retailer,count)
 return rows

def write(rows):
 base=os.environ["SUPABASE_URL"].rstrip("/"); key=os.environ["SUPABASE_SECRET_KEY"]
 # Support both Supabase's new sb_secret_* keys and legacy service_role JWT keys.
 H2={"apikey":key,"Content-Type":"application/json","Prefer":"return=minimal"}
 if not key.startswith("sb_secret_"):
  H2["Authorization"]="Bearer "+key
 def api(method,table,payload=None,params=None): return requests.request(method,base+"/rest/v1/"+table,headers=H2,json=payload,params=params,timeout=25)
 rc={};pc={}; n=0
 for x in rows:
  rname=x["retailer"]
  if rname not in rc:
   r=api("GET","retailers",params={"name":"eq."+rname,"select":"id"});r.raise_for_status();d=r.json()
   if not d:
    r=api("POST","retailers",{"name":rname,"website_url":SOURCES[rname][0]});r.raise_for_status()
    r=api("GET","retailers",params={"name":"eq."+rname,"select":"id"});r.raise_for_status();d=r.json()
   rc[rname]=d[0]["id"]
  k=(x["brand"],x["model"])
  if k not in pc:
   q={"brand":"eq."+x["brand"],"model":"eq."+x["model"],"select":"id","limit":"1"}
   r=api("GET","ram_products",params=q);r.raise_for_status();d=r.json()
   if not d:
    p={z:x[z] for z in ("brand","model","generation","capacity_gb","sticks","speed_mhz","cas_latency")}
    r=api("POST","ram_products",p);r.raise_for_status();r=api("GET","ram_products",params=q);r.raise_for_status();d=r.json()
   pc[k]=d[0]["id"]
  p={"product_id":pc[k],"retailer_id":rc[rname],"condition":"New","price_aud":x["price_aud"],"shipping_aud":0,"availability":x["availability"],"url":x["url"]}
  r=api("POST","price_snapshots",p)
  if r.ok:n+=1
  else:print("[WARN] Supabase",r.status_code,r.text[:200])
 print("[SUMMARY] inserted",n)

if __name__=="__main__":
 rows=collect();print("[SUMMARY] collected",len(rows))
 if os.getenv("SUPABASE_SECRET_KEY"):write(rows)
 else:print("[WARN] SUPABASE_SECRET_KEY missing")
