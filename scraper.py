import re
import sqlite3
import time
import random
import traceback
import warnings

import requests
from bs4 import BeautifulSoup

# Intentar paquete nuevo ddgs (varios backends: Bing, Brave); si no, duckduckgo_search
try:
    from ddgs import DDGS
    SEARCH_BACKEND = "bing"  # Bing suele dar mas resultados que DuckDuckGo en entornos automatizados
    _using_ddgs_new = True
except ImportError:
    with warnings.catch_warnings(action="ignore"):
        from duckduckgo_search import DDGS
    SEARCH_BACKEND = None
    _using_ddgs_new = False

# Consultas que suelen devolver paginas de LinkedIn (evitar site: que en DDG da 0)
SCRAPER_QUERIES = [
    "Data Engineer jobs United States LinkedIn",
    "Data Engineer USA LinkedIn hiring",
    "LinkedIn Data Engineer United States",
]

# User-Agent tipo navegador para que LinkedIn devuelva HTML completo (puede seguir pidiendo login)
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def _normalize_linkedin_url(href):
    if not href:
        return ""
    href = href.strip()
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        return "https://www.linkedin.com" + href
    if not href.startswith("http"):
        return "https://www.linkedin.com" + ("/" if not href.startswith("/") else "") + href
    return href


# Indicadores de ubicacion en Estados Unidos (es/en y variantes)
US_LOCATION_MARKERS = (
    "estados unidos",
    "united states",
    "usa",
    "u.s.a.",
    "u.s.",
    "new york", "nueva york",
    "california", "san francisco", "los angeles",
    "texas", "houston", "dallas", "austin",
    "florida", "miami",
    "washington", "seattle",
    "illinois", "chicago",
    "boston", "massachusetts",
    "denver", "colorado",
    "remote (us)", "remote - us",
)


def is_us_location(location_text):
    """True si el texto de ubicacion indica Estados Unidos (ciudad/país)."""
    if not location_text or not location_text.strip():
        return False
    lower = location_text.lower().strip()
    return any(m in lower for m in US_LOCATION_MARKERS)


def _parse_city_country(location_text):
    """Ej: 'Nueva York, Estados Unidos' -> ('Nueva York', 'USA')."""
    if not location_text or not location_text.strip():
        return None, None
    parts = [p.strip() for p in location_text.split(",") if p.strip()]
    if not parts:
        return None, None
    city = parts[0] if len(parts) > 0 else None
    country_part = parts[-1].lower() if len(parts) > 1 else ""
    if "estados unidos" in country_part or "united states" in country_part or country_part in ("usa", "u.s.a.", "us"):
        return city or None, "USA"
    return city or None, "USA" if is_us_location(location_text) else None


def parse_linkedin_job_html(html_content):
    """
    Extrae titulo del puesto, empresa, descripcion y ubicacion del HTML de LinkedIn.
    - Titulo: enlace a[href*="/jobs/view/"] (ej: "Junior Python Developer").
    - Empresa: enlace data-view-name='job-details-about-company-name-link' o class 'company-name-link'.
    - Descripcion: solo el bloque real dentro de #job-details (div.mt4 o p[dir="ltr"]), no cualquier texto.
    - Ubicacion: span con class tvm__text--low-emphasis (ej: "Nueva York, Estados Unidos").
    """
    if not html_content or len(html_content) < 200:
        return None
    soup = BeautifulSoup(html_content, "html.parser")

    # Titulo del puesto: <a href="/jobs/view/...">Junior Python Developer</a>
    job_title = None
    title_link = soup.select_one('a[href*="/jobs/view/"]')
    if title_link:
        job_title = title_link.get_text(strip=True)
        if len(job_title) > 200:  # descartar si es un bloque de texto (enlace incorrecto)
            job_title = None

    company_name = None
    company_link = soup.select_one('a[data-view-name="job-details-about-company-name-link"]')
    if not company_link:
        company_link = soup.select_one("a[class*='company-name-link']")
    if company_link:
        company_name = company_link.get_text(strip=True)

    # Descripcion: SOLO el bloque real del puesto (id="job-details"), no otros textos de la pagina
    description = None
    job_details = soup.find(id="job-details")
    if job_details:
        # Dentro de #job-details, el contenido real suele estar en div.mt4 > p[dir="ltr"] (evitar titulos/UI)
        content_block = job_details.select_one("div.mt4")
        if not content_block:
            content_block = job_details.select_one("p[dir='ltr']")
        if not content_block:
            content_block = job_details
        description = content_block.get_text(separator="\n", strip=True)
        description = re.sub(r"\n{3,}", "\n\n", description)
        if len(description) < 50:  # descartar si es solo un titulo o vacio
            description = None

    # Ubicacion del puesto: span con tvm__text--low-emphasis (ej. "Nueva York, Estados Unidos")
    location_raw = None
    for span in soup.select("span.tvm__text--low-emphasis"):
        text = span.get_text(strip=True)
        if text and ("," in text or "estados unidos" in text.lower() or "united states" in text.lower()):
            location_raw = text
            break
    if not location_raw:
        for span in soup.select("[class*='tvm__text']"):
            text = span.get_text(strip=True)
            if text and len(text) < 120 and ("," in text or "estados unidos" in text.lower() or "united states" in text.lower()):
                location_raw = text
                break

    if not description and not company_name and not location_raw:
        return None
    city, country = _parse_city_country(location_raw) if location_raw else (None, None)
    return {
        "job_title": job_title or "",
        "company_name": company_name or "",
        "description": description or "",
        "location_raw": location_raw or "",
        "location_city": city,
        "location_country": country,
    }


def fetch_linkedin_job(url, timeout=10):
    """
    Descarga la pagina del trabajo en LinkedIn y extrae empresa y descripcion.
    Si LinkedIn devuelve login o bloquea, devuelve None (se usara el snippet de busqueda).
    """
    url = _normalize_linkedin_url(url)
    if not url or "linkedin.com" not in url.lower():
        return None
    try:
        resp = requests.get(url, headers=REQUEST_HEADERS, timeout=timeout)
        if resp.status_code != 200:
            return None
        return parse_linkedin_job_html(resp.text)
    except Exception:
        return None


# --- FUNCIÓN DE GUARDADO ENRIQUECIDA ---
def save_lead(comp_data, job_title, description, url):
    try:
        conn = sqlite3.connect('qubika_leads.db')
        cursor = conn.cursor()
        
        # 1. Insertamos o actualizamos la EMPRESA con sus detalles
        # Usamos ON CONFLICT para actualizar si la empresa ya existe
        cursor.execute("""
            INSERT INTO companies (name, industry, years_operating, location_city, location_country)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET 
                industry=excluded.industry,
                years_operating=excluded.years_operating,
                location_city=excluded.location_city
        """, (comp_data['name'], comp_data['industry'], comp_data['years'], comp_data['city'], comp_data['country']))
        
        # 2. Obtenemos el ID
        cursor.execute("SELECT id FROM companies WHERE name = ?", (comp_data['name'],))
        c_id = cursor.fetchone()[0]
        
        # 3. Insertamos el TRABAJO
        cursor.execute("""
            INSERT OR IGNORE INTO jobs (company_id, title, description, url) 
            VALUES (?, ?, ?, ?)
        """, (c_id, job_title, description, url))
        
        conn.commit()
    except Exception as e:
        print(f"Error guardando lead: {e}")
    finally:
        conn.close()

# --- DATOS DE RESPALDO (DEMO) ---
def inject_backup_data():
    print("\n[*] Inyectando datos sintéticos enriquecidos...")
    
    mock_leads = [
        {
            "comp": {"name": "CloudScale Corp", "industry": "SaaS / Fintech", "years": 7, "city": "San Francisco", "country": "USA"},
            "job": "Senior Data Engineer",
            "desc": "Required: Snowflake, AWS S3, Airflow. We are struggling with high egress fees and complex ETL migrations.",
            "url": "https://linkedin.com/jobs/view/demo1"
        },
        {
            "comp": {"name": "OldBank & Co", "industry": "Banking & Insurance", "years": 45, "city": "New York", "country": "USA"},
            "job": "Platform Lead",
            "desc": "Managing legacy On-premise Hadoop clusters and SQL Server. Looking to modernize to a cloud-native Lakehouse.",
            "url": "https://linkedin.com/jobs/view/demo2"
        },
        {
            "comp": {"name": "Logistics Global", "industry": "Supply Chain", "years": 22, "city": "Chicago", "country": "USA"},
            "job": "Analytics Engineer",
            "desc": "Experience with dbt and Snowflake required. We have data redundancy issues across multiple cloud regions.",
            "url": "https://linkedin.com/jobs/view/demo3"
        }
    ]
    
    for item in mock_leads:
        print(f"   + Generando perfil completo para: {item['comp']['name']}")
        save_lead(item['comp'], item['job'], item['desc'], item['url'])

# --- SCRAPER REAL ---
def _fetch_results(ddgs, query, max_results=10):
    """Devuelve resultados como lista. Con ddgs (nuevo) es lista; con duckduckgo_search es generador."""
    kwargs = {"query": query, "region": "us-en", "max_results": max_results}
    if _using_ddgs_new and SEARCH_BACKEND:
        kwargs["backend"] = SEARCH_BACKEND
    raw = ddgs.text(**kwargs)
    return list(raw) if hasattr(raw, "__iter__") and not isinstance(raw, list) else (raw or [])


def run_scraper():
    print("[*] Buscando leads en tiempo real...")
    if _using_ddgs_new:
        print(f"   (Usando paquete ddgs con backend: {SEARCH_BACKEND})")
    found_any = False

    try:
        with DDGS() as ddgs:
            for query in SCRAPER_QUERIES:
                print(f"   Consulta: {query!r}")
                time.sleep(random.uniform(1.0, 2.5))  # Reduce bloqueos por rate limit
                results = _fetch_results(ddgs, query, max_results=8)
                print(f"   Resultados obtenidos: {len(results)}")

                for r in results:
                    href = r.get("href") or r.get("link", "")
                    if "linkedin.com" not in href.lower():
                        continue
                    title_full = r.get("title", "Data Engineer")
                    body = r.get("body") or r.get("snippet", "") or "No description"

                    comp_real = {
                        "name": "Empresa Detectada (LinkedIn)",
                        "industry": "Technology",
                        "years": random.randint(5, 20),
                        "city": "United States",
                        "country": "USA",
                    }
                    if "-" in title_full:
                        comp_real["name"] = title_full.split("-")[-1].strip()

                    # Obtener titulo, descripcion real, empresa y ubicacion desde la pagina de LinkedIn
                    time.sleep(random.uniform(1.5, 3.0))
                    job_data = fetch_linkedin_job(href)
                    if not job_data:
                        continue  # Sin datos de la pagina, no guardar (evitar descripciones del snippet)
                    if not job_data.get("description"):
                        continue  # Solo guardar cuando hay descripcion real del puesto, no cualquier texto
                    if job_data.get("job_title"):
                        title_full = job_data["job_title"]
                    if job_data.get("company_name"):
                        comp_real["name"] = job_data["company_name"]
                    body = job_data["description"]
                    if job_data.get("location_city") is not None:
                        comp_real["city"] = job_data["location_city"] or comp_real["city"]
                    if job_data.get("location_country"):
                        comp_real["country"] = job_data["location_country"]
                    if job_data.get("location_raw") and not is_us_location(job_data["location_raw"]):
                        continue

                    save_lead(comp_real, title_full, body, _normalize_linkedin_url(href))
                    found_any = True

                if found_any:
                    break

            if not found_any:
                print("   [!] No se encontraron resultados de LinkedIn. Usando datos de respaldo.")
                inject_backup_data()
            else:
                print("[OK] Leads reales capturados.")
    except Exception as e:
        print(f"   [ERROR] Scraper: {e}")
        traceback.print_exc()
        inject_backup_data()

if __name__ == "__main__":
    run_scraper()