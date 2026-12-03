"""Australian RAM price collector using public retailer catalogue/product pages."""
from __future__ import annotations
import json, os, re, time
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

UA = "AU-RAM-Watch/1.0 (+https://github.com/Hachigoa/Australia-Ram-Price-Index)"
HEADERS = {"User-Agent": UA, "Accept-Language": "en-AU,en;q=0.9"}
TIMEOUT, DELAY, MAX_PRODUCTS = 25, 0.7, 120

@dataclass
class Source:
    name: str
    website: str
    categories: list[str]

SOURCES = [
    Source("PLE","https://www.ple.com.au",[
        "https://www.ple.com.au/Categories/1188/DDR5-Desktop-Memory",
        "https://www.ple.com.au/categories/1190/ddr4-desktop-memory"]),
    Source("Scorptec","https://www.scorptec.com.au",[
        "https://www.scorptec.com.au/product/memory/ddr5-desktop-memory",
        "https://www.scorptec.com.au/product/memory/ddr4-desktop-memory"]),
    Source("Umart","https://www.umart.com.au",[
        "https://www.umart.com.au/pc-parts/computer-parts-613"]),
    Source("Mwave","https://www.mwave.com.au",[
        "https://www.mwave.com.au/collections/pc-ddr5",
        "https://www.mwave.com.au/collections/pc-ddr4"]),
    Source("MSY","https://www.msy.com.au",[
        "https://www.msy.com.au/pc-parts/computer-parts/memory-ram/ddr5-ram-1085",
        "https://www.msy.com.au/pc-parts/computer-parts/memory-ram/ddr4-ram-1084"]),
]
session=requests.Session(); session.headers.update(HEADERS)

def get(url):
    try:
        r=session.get(url,timeout=TIMEOUT); r.raise_for_status(); time.sleep(DELAY); return r
    except requests.RequestException as e:
        print(f"[WARN] {url}: {e}"); return None

def clean(s): return re.sub(r"\s+"," ",s or "").strip()

def jsonld_products(soup):
    out=[]
    for node in soup.select('script[type="application/ld+json"]'):
        try: data=json.loads(node.string or node.get_text())
        except Exception: continue
        stack=data if isinstance(data,list) else [data]
        for x in list(stack):
            if isinstance(x,dict) and isinstance(x.get("@graph"),list): stack.extend(x["@graph"])
        for x in stack:
            if isinstance(x,dict) and (x.get("@type")=="Product" or "Product" in (x.get("@type") if isinstance(x.get("@type"),list) else [])): out.append(x)
    return out

def product_links(page_url,soup):
    host=urlparse(page_url).netloc; links=[]
    for a in soup.find_all("a",href=True):
        u=urljoin(page_url,a["href"]).split("#")[0]
        if urlparse(u).netloc!=host: continue
        blob=(clean(a.get_text(" ",strip=True))+" "+u).lower()
        if any(k in blob for k in ("ddr4","ddr5","memory","ram")) and any(k in blob for k in ("/products/","/product/","/item/")): links.append(u)
    return list(dict.fromkeys(links))

def next_page(page_url,soup):
    for a in soup.find_all("a",href=True):
        rel=[str(x).lower() for x in (a.get("rel") or [])]
        label=clean(a.get_text(" ",strip=True)).lower()
        if "next" in rel or label in {"next",">","›","next page"}: return urljoin(page_url,a["href"])
    return None

def parse_product(url):
    r=get(url)
    if not r: return None
    soup=BeautifulSoup(r.text,"html.parser"); products=jsonld_products(soup); p=products[0] if products else {}
    h1=soup.find("h1"); title=clean(h1.get_text(" ",strip=True) if h1 else "")
    name=clean(p.get("name")) or title
    text=clean(soup.get_text(" ",strip=True)); low=(name+" "+text[:12000]).lower()
    if "ddr5" not in low and "ddr4" not in low: return None
    if any(x in low for x in ("so-dimm","sodimm","laptop memory","notebook memory")): return None
    generation="DDR5" if "ddr5" in low else "DDR4"

    offers=p.get("offers",{})
    if isinstance(offers,list): offers=offers[0] if offers else {}
    price=offers.get("price") if isinstance(offers,dict) else None
    if price is None:
        tag=soup.select_one('meta[itemprop="price"],meta[property="product:price:amount"]')
        price=tag.get("content") if tag else None
    if price is None:
        m=re.search(r'(?<!\d)\$\s*([0-9][0-9,]*(?:\.\d{1,2})?)',text); price=m.group(1) if m else None
    try: price=float(str(price).replace(",","").replace("$",""))
    except (TypeError,ValueError): return None
    if not 0<price<=30000: return None

    m=re.search(r'(?:^|\s)(\d{1,3})\s*GB\b',name,re.I) or re.search(r'(\d{1,3})\s*GB\b',text[:5000],re.I)
    if not m: return None
    cap=int(m.group(1))
    m=re.search(r'\((\d+)\s*x\s*\d+\s*GB\)',name,re.I); sticks=int(m.group(1)) if m else None
    m=re.search(r'\b(\d{4,5})\s*(?:MHz|MT/s)\b',name,re.I) or re.search(r'\b(\d{4,5})\s*(?:MHz|MT/s)\b',text[:6000],re.I)
    speed=int(m.group(1)) if m else None
    m=re.search(r'\bCL\s*(\d{1,3})\b',name,re.I) or re.search(r'\bCL\s*(\d{1,3})\b',text[:8000],re.I)
    cas=int(m.group(1)) if m else None
    brand=p.get("brand"); brand=brand.get("name") if isinstance(brand,dict) else brand
    brand=clean(brand) or (name.split()[0] if name else "Unknown")
    model=clean(p.get("sku") or p.get("mpn")) or name
    availability=clean(offers.get("availability","") if isinstance(offers,dict) else "")
    availability=availability.rsplit("/",1)[-1] if availability else "Unknown"
    return {"brand":brand,"model":model,"generation":generation,"capacity_gb":cap,"sticks":sticks,
            "speed_mhz":speed,"cas_latency":cas,"price_aud":round(price,2),"condition":"New",
            "availability":availability,"url":url}

def collect_source(source):
    rows=[]; seen=set()
    for category in source.categories:
        page=category; pages=0
        while page and pages<8 and len(rows)<MAX_PRODUCTS:
            pages+=1; r=get(page)
            if not r: break
            soup=BeautifulSoup(r.text,"html.parser")
            for u in product_links(page,soup):
                if u in seen or len(rows)>=MAX_PRODUCTS: continue
                seen.add(u); item=parse_product(u)
                if item:
                    item["retailer"]=source.name; rows.append(item)
                    print(f"[OK] {source.name}: {item['brand']} {item['model']} price={item['price_aud']}")
            page=next_page(page,soup)
    return rows

def supabase_write(rows):
    base=os.environ["SUPABASE_URL"].rstrip("/"); key=os.environ["SUPABASE_SECRET_KEY"]
    headers={"apikey":key,"Authorization":f"Bearer {key}","Content-Type":"application/json","Prefer":"return=minimal"}
    def api(method,table,payload=None,params=None):
        return requests.request(method,f"{base}/rest/v1/{table}",headers=headers,json=payload,params=params,timeout=TIMEOUT)
    retailer_cache={}; product_cache={}; inserted=0
    for row in rows:
        rn=row["retailer"]
        if rn not in retailer_cache:
            r=api("GET","retailers",params={"name":f"eq.{rn}","select":"id"}); r.raise_for_status(); data=r.json()
            if not data:
                r=api("POST","retailers",{"name":rn,"website_url":next(s.website for s in SOURCES if s.name==rn)}); r.raise_for_status()
                r=api("GET","retailers",params={"name":f"eq.{rn}","select":"id"}); r.raise_for_status(); data=r.json()
            retailer_cache[rn]=data[0]["id"]
        pk=(row["brand"],row["model"])
        if pk not in product_cache:
            params={"brand":f"eq.{row['brand']}","model":f"eq.{row['model']}","select":"id","limit":"1"}
            r=api("GET","ram_products",params=params); r.raise_for_status(); data=r.json()
            if not data:
                payload={k:row[k] for k in ("brand","model","generation","capacity_gb","sticks","speed_mhz","cas_latency")}
                r=api("POST","ram_products",payload); r.raise_for_status()
                r=api("GET","ram_products",params=params); r.raise_for_status(); data=r.json()
            product_cache[pk]=data[0]["id"]
        payload={"product_id":product_cache[pk],"retailer_id":retailer_cache[rn],"condition":"New",
                 "price_aud":row["price_aud"],"shipping_aud":0,"availability":row["availability"],"url":row["url"]}
        r=api("POST","price_snapshots",payload)
        if r.status_code>=300: print(f"[WARN] insert failed {r.status_code}: {r.text[:250]}")
        else: inserted+=1
    return inserted

def collect_all():
    rows=[]
    for source in SOURCES:
        try:
            part=collect_source(source); print(f"[SUMMARY] {source.name}: {len(part)} products"); rows.extend(part)
        except Exception as e: print(f"[ERROR] {source.name}: {e}")
    return rows

if __name__=="__main__":
    rows=collect_all(); print(f"[SUMMARY] Collected {len(rows)} listings")
    if os.getenv("SUPABASE_SECRET_KEY"):
        print(f"[SUMMARY] Inserted {supabase_write(rows)} snapshots")
    else:
        print("[WARN] SUPABASE_SECRET_KEY missing; collection only.")
