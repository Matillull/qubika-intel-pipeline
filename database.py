import sqlite3

def init_db():
    conn = sqlite3.connect('qubika_leads.db')
    cursor = conn.cursor()
    
    # Tabla de Empresas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            industry TEXT DEFAULT 'Tech',
            location_city TEXT DEFAULT 'Remote',
            location_country TEXT DEFAULT 'USA'
        )
    ''')
    
    # Tabla de Trabajos (Añadimos Salary y Posted_Date)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            title TEXT,
            description TEXT,
            url TEXT UNIQUE,
            salary TEXT,
            posted_date TEXT,
            detected_stack TEXT,
            savings_potential TEXT,
            savings_reasoning TEXT,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (company_id) REFERENCES companies (id)
        )
    ''')
    conn.commit()
    conn.close()
    print("✅ Base de Datos preparada para info detallada (Sueldos + Fechas).")

if __name__ == "__main__":
    init_db()