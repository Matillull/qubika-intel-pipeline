import time
import random
import sqlite3
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# --- CONFIGURACIÓN DEL DRIVER ---
def setup_driver():
    options = webdriver.ChromeOptions()
    # User Agent rotativo o fijo de alta credibilidad
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

# --- MANEJO DE INTERFAZ (Modales y Botones) ---

def handle_popups(driver):
    """
    Intenta cerrar el modal de 'Únete a LinkedIn' usando el selector que encontraste.
    """
    try:
        # Tu selector exacto para el botón de cerrar
        close_btn = driver.find_element(By.CLASS_NAME, "modal__dismiss")
        close_btn.click()
        print("   ✅ Modal 'Únete a LinkedIn' cerrado.")
        time.sleep(1)
    except:
        pass # Si no está, seguimos

def expand_description(driver):
    """
    Busca el botón 'Show more' para desplegar la descripción completa.
    """
    try:
        # Selector basado en tu HTML: show-more-less-html__button--more
        show_more = driver.find_element(By.CSS_SELECTOR, "button.show-more-less-html__button--more")
        driver.execute_script("arguments[0].click();", show_more)
        print("   ⬇️ Descripción expandida.")
        time.sleep(1)
    except:
        # A veces la descripción es corta y no tiene botón, no es un error.
        pass

# --- PARSEO DE DATOS (Tu investigación aplicada) ---

def extract_job_data(html_content, url):
    soup = BeautifulSoup(html_content, 'html.parser')
    data = {}

    # 1. Nombre de la Empresa
    try:
        # Tu HTML: topcard__org-name-link
        data['company'] = soup.find('a', class_='topcard__org-name-link').text.strip()
    except:
        data['company'] = "Empresa Confidencial"

    # 2. Título (Generalmente es un h1 en la página de detalle)
    try:
        data['title'] = soup.find('h1', class_='top-card-layout__title').text.strip()
    except:
        data['title'] = "Data Engineer" # Fallback

    # 3. Ubicación
    try:
        # Tu HTML: topcard__flavor topcard__flavor--bullet
        data['location'] = soup.find('span', class_='topcard__flavor--bullet').text.strip()
    except:
        data['location'] = "Remoto/USA"

    # 4. Antigüedad del post
    try:
        # Tu HTML: posted-time-ago__text
        data['posted_time'] = soup.find('span', class_='posted-time-ago__text').text.strip()
    except:
        data['posted_time'] = "Reciente"

    # 5. Salario (Dato clave que encontraste)
    try:
        # Tu HTML: salary compensation__salary
        salary_div = soup.find('div', class_='compensation__salary')
        if salary_div:
            data['salary'] = salary_div.text.strip()
        else:
            data['salary'] = "No especificado"
    except:
        data['salary'] = "No especificado"

    # 6. Descripción Completa
    try:
        # Tu HTML: description__text description__text--rich
        # Buscamos dentro del markup para obtener el texto limpio
        desc_container = soup.find('div', class_='show-more-less-html__markup')
        if desc_container:
            # Convertimos a texto preservando saltos de línea para que sea legible
            data['description'] = desc_container.get_text(separator="\n").strip()
        else:
            data['description'] = "Descripción no disponible."
    except:
        data['description'] = "Error al extraer descripción."

    data['url'] = url
    return data

# --- GUARDADO EN DB (Adaptado para incluir los nuevos datos) ---

def save_rich_lead(lead):
    conn = sqlite3.connect('qubika_leads.db')
    cursor = conn.cursor()
    
    # Insertamos la empresa con ubicación real
    country = "USA" # Asumimos USA por defecto si no se puede parsear
    if "Canada" in lead['location']: country = "Canada"
    
    cursor.execute("""
        INSERT INTO companies (name, industry, location_city, location_country)
        VALUES (?, 'Tech Detected', ?, ?)
        ON CONFLICT(name) DO UPDATE SET location_city=excluded.location_city
    """, (lead['company'], lead['location'], country))
    
    cursor.execute("SELECT id FROM companies WHERE name = ?", (lead['company'],))
    c_id = cursor.fetchone()[0]
    
    # Enriquecemos la descripción con el salario y la fecha para que el dashboard lo muestre
    rich_description = f"💰 Rango Salarial: {lead['salary']}\n🕒 Publicado: {lead['posted_time']}\n\n{lead['description']}"
    
    cursor.execute("""
        INSERT OR IGNORE INTO jobs (company_id, title, description, url)
        VALUES (?, ?, ?, ?)
    """, (c_id, lead['title'], rich_description, lead['url']))
    
    conn.commit()
    conn.close()
    print(f"💾 Guardado: {lead['title']} en {lead['company']}")

# --- FLUJO PRINCIPAL ---

def run_scraper():
    driver = setup_driver()
    links = []
    
    # PASO 1: OBTENER LISTA DE LINKS (Scroll rápido en página de búsqueda)
    try:
        print("🔍 Paso 1: Recolectando URLs de la lista...")
        url_search = "https://www.linkedin.com/jobs/search?keywords=Data%20Engineer&location=United%20States&f_TPR=r604800"
        driver.get(url_search)
        time.sleep(3)
        handle_popups(driver)
        
        # Hacemos un par de scrolls para cargar ~10-15 ofertas
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            handle_popups(driver)
            
        # Extraemos los hrefs de las tarjetas
        soup_list = BeautifulSoup(driver.page_source, 'html.parser')
        cards = soup_list.find_all('a', class_='base-card__full-link')
        
        for card in cards:
            href = card['href'].split('?')[0] # Limpiamos tracking
            if href not in links:
                links.append(href)
        
        print(f"✅ Se encontraron {len(links)} vacantes para analizar en detalle.")

    except Exception as e:
        print(f"Error en fase de lista: {e}")

    # PASO 2: VISITAR CADA LINK Y EXTRAER DETALLES (Tu estrategia HTML)
    print("🔬 Paso 2: Analizando detalle de cada oferta...")
    
    for i, link in enumerate(links[:5]): # Limitamos a 5 para la prueba
        try:
            print(f"   [{i+1}/{len(links[:5])}] Navegando a oferta...")
            driver.get(link)
            
            # Espera aleatoria humana
            time.sleep(random.uniform(2, 4))
            
            # 1. Cerrar Modal si aparece (Tu selector)
            handle_popups(driver)
            
            # 2. Expandir descripción (Tu selector)
            expand_description(driver)
            
            # 3. Extraer HTML y Parsear
            lead_data = extract_job_data(driver.page_source, link)
            
            # 4. Guardar
            save_rich_lead(lead_data)
            
        except Exception as e:
            print(f"   ⚠️ Error analizando oferta individual: {e}")
            continue

    driver.quit()
    print("🏁 Proceso finalizado.")

if __name__ == "__main__":
    run_scraper()