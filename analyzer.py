import re
import sqlite3


def _strip_html(text):
    """Quita etiquetas HTML y deja solo texto para analizar."""
    if not text:
        return ""
    # Eliminar etiquetas
    clean = re.sub(r"<[^>]+>", " ", text)
    # Normalizar espacios
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


def analyze():
    conn = sqlite3.connect("qubika_leads.db")
    cursor = conn.cursor()

    cursor.execute("SELECT id, title, description FROM jobs WHERE status = 'Pending'")
    jobs = cursor.fetchall()

    for j_id, title, desc in jobs:
        desc_plain = _strip_html(desc) if desc else ""
        desc_lower = desc_plain.lower()
        
        if "snowflake" in desc_lower:
            stack = "Snowflake / Cloud"
            savings = "30%"
            reason = "Detección de Snowflake: Potencial de ahorro eliminando 'Egress Fees' y unificando storage."
        elif "legacy" in desc_lower or "on-premise" in desc_lower or "hadoop" in desc_lower:
            stack = "Legacy / On-Prem"
            savings = "45%"
            reason = "Detección de Infraestructura Antigua: Migración crítica a Databricks Serverless."
        else:
            stack = "Generic Cloud"
            savings = "15%"
            reason = "Optimización de Workflows y orquestación de datos."
        
        cursor.execute('''
            UPDATE jobs SET detected_stack=?, savings_potential=?, savings_reasoning=?, status='Analyzed'
            WHERE id=?
        ''', (stack, savings, reason, j_id))
    
    conn.commit()
    conn.close()
    print(f"🧠 Análisis completado para {len(jobs)} nuevos leads.")

if __name__ == "__main__":
    analyze()