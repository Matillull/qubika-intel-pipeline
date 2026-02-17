import re
import sqlite3

def _strip_html(text):
    if not text: return ""
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean

def analyze():
    conn = sqlite3.connect("qubika_leads.db")
    cursor = conn.cursor()

    # Traemos también el salario para el análisis
    cursor.execute("SELECT id, title, description, salary FROM jobs WHERE status = 'Pending'")
    jobs = cursor.fetchall()

    for j_id, title, desc, salary in jobs:
        desc_plain = _strip_html(desc) if desc else ""
        desc_lower = desc_plain.lower()
        
        # Lógica de Scoring: ¿Es un lead de alto valor?
        high_budget = False
        if salary and any(char.isdigit() for char in salary):
            # Si el salario menciona números grandes (ej: 150.000), es high budget
            nums = re.findall(r'\d+', salary.replace('.', '').replace(',', ''))
            if any(int(n) > 100000 for n in nums):
                high_budget = True

        # Clasificación por Stack
        if "pyspark" in desc_lower or "databricks" in desc_lower:
            stack = "Databricks / Spark"
            savings = "20%"
            reason = "Optimización de costos en clusters y gobernanza con Unity Catalog."
        elif "snowflake" in desc_lower:
            stack = "Snowflake"
            savings = "30%"
            reason = "Migración a Databricks para unificar AI + Data sin costos de salida (Egress)."
        elif "legacy" in desc_lower or "hadoop" in desc_lower:
            stack = "On-Premise Legacy"
            savings = "50%"
            reason = "Modernización urgente: reducción masiva de mantenimiento físico."
        else:
            stack = "Modern Cloud"
            savings = "15%"
            reason = "Afinamiento de pipelines y automatización de procesos."

        if high_budget:
            reason = "⭐ LEAD PREMIUM: " + reason

        cursor.execute('''
            UPDATE jobs SET detected_stack=?, savings_potential=?, savings_reasoning=?, status='Analyzed'
            WHERE id=?
        ''', (stack, savings, reason, j_id))
    
    conn.commit()
    conn.close()
    print(f"🧠 Análisis completado. {len(jobs)} leads listos para el Dashboard.")

if __name__ == "__main__":
    analyze()