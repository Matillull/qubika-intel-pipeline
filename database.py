import sqlite3

def init_db():
    conn = sqlite3.connect('qubika_leads.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            industry TEXT DEFAULT 'Tech'
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            title TEXT,
            url TEXT,
            detected_stack TEXT,
            savings_potential TEXT,
            savings_reasoning TEXT,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (company_id) REFERENCES companies (id)
        )
    ''')
    conn.commit()
    conn.close()
    print("✅ Base de datos inicializada.")

if __name__ == "__main__":
    init_db()