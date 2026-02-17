import sqlite3
import os

DB_NAME = 'qubika_leads.db'

def init_db():
    # Si quieres empezar limpio cada vez, descomenta la siguiente línea:
    # if os.path.exists(DB_NAME): os.remove(DB_NAME)

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Tabla de Compañías
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            industry TEXT,
            location_city TEXT,
            location_country TEXT
        )
    ''')
    
    # Tabla de Jobs (Con soporte para Urgencia y Evidencia)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            title TEXT,
            
            -- Datos crudos y limpios
            description TEXT,           -- Texto completo original
            clean_description TEXT,     -- SOLO Rol + Skills
            
            url TEXT,
            salary TEXT,
            posted_date TEXT DEFAULT CURRENT_TIMESTAMP,
            contact_info TEXT,
            
            -- Análisis Qubika (Brain Layer)
            status TEXT DEFAULT 'Pending',
            detected_stack TEXT,
            savings_potential TEXT,
            urgency_level TEXT,         -- NUEVO: Critical, High, Medium, Low
            
            -- Narrativa y Evidencia
            simple_explanation TEXT,   -- Historia de venta
            evidence_snippet TEXT,     -- La frase "smoking gun"
            gap_reasoning TEXT,        -- Por qué nos necesitan
            
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print(f"✅ Base de datos '{DB_NAME}' configurada con soporte para Matriz de Dolor.")

if __name__ == "__main__":
    init_db()