import time
import random
import sqlite3
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# --- CONFIGURACIÓN DEL DRIVER ---
def setup_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

# --- LIMPIEZA INTELIGENTE DE TEXTO ---
def smart_clean_description(html_content):
    """
    Deja SOLO requisitos, hard skills y soft skills.
    Excluye: lo que hará el empleado (responsibilities), misión de la empresa, about us, benefits.
    """
    if not html_content:
        return "Descripción no disponible"

    soup = BeautifulSoup(html_content, 'html.parser')
    text_lines = []

    # Solo empezar a grabar en secciones de requisitos/skills (no en rol ni responsabilidades)
    start_keywords = [
        "requirements", "qualifications", "skills", "tech stack", "what you bring",
        "must have", "nice to have", "competencies", "experience with", "we're looking for",
        "you have", "required skills", "preferred skills", "soft skills", "hard skills"
    ]
    # Parar en beneficios, misión, sobre la empresa, legal
    stop_keywords = [
        "benefits", "perks", "about us", "about the company", "equal opportunity",
        "compensation", "eeoc", "why join", "mission", "our mission", "what we do",
        "responsibilities", "what you will do", "about the role", "day to day"
    ]
    # No iniciar grabación con estas (son descripción del rol, no requisitos)
    skip_as_start = ["about the role", "responsibilities", "what you will do", "summary"]

    recording = False

    for element in soup.find_all(['p', 'ul', 'li', 'h2', 'h3', 'h4', 'strong', 'div']):
        text = element.get_text().strip()
        lower_text = text.lower()

        # Empezar a grabar solo si vemos un título de requisitos/skills (y no de rol)
        if not recording and len(text) < 60:
            if any(k in lower_text for k in start_keywords) and not any(k in lower_text for k in skip_as_start):
                recording = True

        # Parar si llegamos a beneficios, misión, etc.
        if recording and len(text) < 60 and any(k in lower_text for k in stop_keywords):
            break

        if recording and text:
            if element.name == 'li':
                text_lines.append(f"• {text}")
            elif element.name in ['h2', 'h3', 'h4', 'strong']:
                text_lines.append(f"\n**{text}**")
            else:
                text_lines.append(text)

    cleaned_text = "\n".join(text_lines).strip()

    if len(cleaned_text) < 80:
        return soup.get_text(separator="\n").strip()

    return cleaned_text

# Keywords de stack: si no aparece ninguno en la oferta (incl. responsabilidades), no guardamos.
# Coincide con las tecnologías que analizamos en analyzer + señales de arquitectura moderna.
STACK_KEYWORDS = [
    "snowflake", "databricks", "spark", "oracle", "sql server", "mainframe", "sap", "teradata",
    "redshift", "bigquery", "airflow", "dbt", "machine learning", "etl", "legacy",
    "aws", "azure", "gcp", "kafka", "terraform", "kubernetes", "data lake", "data platform",
    "cloud migration", "moderniz", "real-time", "ml pipeline", "scaling data"
]

def has_stack_in_description(text):
    """True si la oferta menciona algún stack (busca en descripción completa, incl. responsabilidades)."""
    if not text:
        return False
    lower = text.lower()
    return any(k in lower for k in STACK_KEYWORDS)


# --- PARSEO ---
def extract_job_data(html_content, url):
    soup = BeautifulSoup(html_content, 'html.parser')
    data = {}

    try: data['company'] = soup.find('a', class_='topcard__org-name-link').text.strip()
    except: data['company'] = "Empresa Confidencial"

    try: data['title'] = soup.find('h1', class_='top-card-layout__title').text.strip()
    except: data['title'] = "Data Job"

    try: data['location'] = soup.find('span', class_='topcard__flavor--bullet').text.strip()
    except: data['location'] = "USA"

    try: 
        salary_div = soup.find('div', class_='compensation__salary')
        data['salary'] = salary_div.get_text(separator=" ").strip() if salary_div else "No especificado"
    except: data['salary'] = "No especificado"

    # Extracción de Descripción
    try:
        desc_container = soup.find('div', class_='show-more-less-html__markup')
        if desc_container:
            # Guardamos HTML crudo para procesar
            html_str = str(desc_container)
            data['description'] = desc_container.get_text(separator="\n").strip() # Texto completo
            data['clean_description'] = smart_clean_description(html_str) # Texto filtrado
        else:
            data['description'] = "Sin descripción"
            data['clean_description'] = "Sin descripción"
    except:
        data['description'] = "Error"
        data['clean_description'] = "Error"

    # Intentar sacar email del texto limpio
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', data['description'])
    data['contact_info'] = ", ".join(set(emails)) if emails else "No detectado"
    data['url'] = url
    
    return data

def save_lead(lead):
    conn = sqlite3.connect('qubika_leads.db')
    cursor = conn.cursor()
    
    country = "USA"
    if "Canada" in lead['location']: country = "Canada"
    
    cursor.execute("""
        INSERT INTO companies (name, industry, location_city, location_country)
        VALUES (?, 'Tech Detected', ?, ?)
        ON CONFLICT(name) DO UPDATE SET location_city=excluded.location_city
    """, (lead['company'], lead['location'], country))
    
    cursor.execute("SELECT id FROM companies WHERE name = ?", (lead['company'],))
    c_id = cursor.fetchone()[0]
    
    cursor.execute("""
        INSERT OR IGNORE INTO jobs (company_id, title, description, clean_description, url, salary, contact_info)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (c_id, lead['title'], lead['description'], lead['clean_description'], lead['url'], lead['salary'], lead['contact_info']))
    
    conn.commit()
    conn.close()
    print(f"💾 Guardado: {lead['title']} en {lead['company']}")

def run_scraper():
    driver = setup_driver()
    links = []
    
    try:
        print("🔍 Buscando vacantes...")
        # URL Data Engineer USA
        url_search = "https://www.linkedin.com/jobs/search?keywords=Data%20Engineer&location=United%20States&f_TPR=r604800"
        driver.get(url_search)
        time.sleep(3)
        
        # Scroll para cargar
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            try: driver.find_element(By.CLASS_NAME, "modal__dismiss").click()
            except: pass
            
        soup_list = BeautifulSoup(driver.page_source, 'html.parser')
        cards = soup_list.find_all('a', class_='base-card__full-link')
        
        for card in cards:
            href = card['href'].split('?')[0]
            if href not in links: links.append(href)
            
        print(f"✅ Encontradas {len(links)} vacantes.")

    except Exception as e:
        print(f"Error lista: {e}")

    # Scrapear más ofertas para obtener ~10 leads (algunas se descartan si no tienen stack)
    max_to_scrape = 20
    saved = 0
    print(f"🔬 Analizando ofertas (hasta {max_to_scrape}, solo guardamos si hay stack tecnológico)...")
    for i, link in enumerate(links[:max_to_scrape]):
        if saved >= 10:
            print(f"✅ Ya tenemos 10 leads. Deteniendo.")
            break
        try:
            driver.get(link)
            time.sleep(random.uniform(2, 4))
            try: driver.find_element(By.CLASS_NAME, "modal__dismiss").click()
            except: pass
            try: driver.find_element(By.CSS_SELECTOR, "button.show-more-less-html__button--more").click()
            except: pass
            time.sleep(1)

            lead_data = extract_job_data(driver.page_source, link)
            # Solo guardar si hay stack en la oferta (descripción completa = rol + responsabilidades + requisitos)
            if not has_stack_in_description(lead_data["description"]):
                print(f"⏭️ Sin stack detectado, omitido: {lead_data.get('title', '')[:50]}...")
                continue
            save_lead(lead_data)
            saved += 1
        except Exception as e:
            print(f"⚠️ Error: {e}")
            continue

    driver.quit()
    print("🏁 Scraper finalizado.")

if __name__ == "__main__":
    run_scraper()