import sqlite3
import time
from duckduckgo_search import DDGS

def save_lead(company, title, url):
    conn = sqlite3.connect('qubika_leads.db')
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO companies (name) VALUES (?)", (company,))
    cursor.execute("SELECT id FROM companies WHERE name = ?", (company,))
    c_id = cursor.fetchone()[0]
    cursor.execute("INSERT OR IGNORE INTO jobs (company_id, title, url) VALUES (?, ?, ?)", (c_id, title, url))
    conn.commit()
    conn.close()

def run_scraper():
    print("🔍 Buscando en LinkedIn USA...")
    with DDGS() as ddgs:
        results = ddgs.text('"Data Engineer" job USA site:linkedin.com/jobs/view', max_results=10)
        for r in results:
            # Limpieza simple de texto
            parts = r['title'].split('|')
            title = parts[0].strip()
            company = parts[1].strip() if len(parts) > 1 else "Empresa Inc."
            save_lead(company, title, r['href'])
            print(f"➕ Lead detectado: {company}")
    print("✅ Scrapeo finalizado.")

if __name__ == "__main__":
    run_scraper()