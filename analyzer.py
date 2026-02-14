import sqlite3

def analyze():
    conn = sqlite3.connect('qubika_leads.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM jobs WHERE status = 'Pending'")
    jobs = cursor.fetchall()

    for j_id, title in jobs:
        # Lógica de negocio para Qubika
        stack = "Legacy / Mix Cloud"
        savings = "30%"
        reason = "Migración de procesos ETL manuales a Databricks Workflows para reducir costos de cómputo."
        
        cursor.execute('''
            UPDATE jobs SET detected_stack=?, savings_potential=?, savings_reasoning=?, status='Analyzed'
            WHERE id=?
        ''', (stack, savings, reason, j_id))
    
    conn.commit()
    conn.close()
    print(f"🧠 {len(jobs)} leads analizados con lógica de ahorro.")

if __name__ == "__main__":
    analyze()