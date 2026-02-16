import streamlit as st
import sqlite3
import pandas as pd

st.set_page_config(page_title="Qubika Intel", layout="wide")

def load_data():
    conn = sqlite3.connect('qubika_leads.db')
    # Traemos TODOS los datos nuevos
    query = """
        SELECT j.id AS job_id, c.name, c.industry, c.years_operating, c.location_city, c.location_country,
               j.title, j.description, j.savings_potential, j.savings_reasoning, j.url
        FROM jobs j JOIN companies c ON j.company_id = c.id
        WHERE j.status = 'Analyzed'
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

st.title("🚀 Pipeline de Inteligencia de Mercado")
st.markdown("### Oportunidades de Migración a Databricks")
st.markdown("---")

df = load_data()

if df.empty:
    st.info("Esperando ejecución del pipeline... (Corre scraper.py y analyzer.py)")
else:
    for _, row in df.iterrows():
        # Usamos un contenedor con borde para que parezca una "Card"
        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 1, 1])
            
            with c1:
                st.header(f"🏢 {row['name']}")
                st.write(f"**Puesto:** {row['title']}")
                
                # --- NUEVO: Detalles de la Empresa (Expander) ---
                with st.expander("ℹ️ Ver Detalles de la Empresa"):
                    st.markdown(f"""
                    - **Industria:** {row['industry']}
                    - **Antigüedad:** {row['years_operating']} años
                    - **Ubicación:** {row['location_city']}, {row['location_country']}
                    """)

            with c2:
                st.metric("Potencial de Ahorro", row['savings_potential'])
                st.caption(f"Motivo: {row['savings_reasoning']}")
            
            with c3:
                st.write("") # Espaciador
                # --- NUEVO: Detalles del Trabajo (Botón toggle) ---
                if st.button("📄 Ver Descripción Técnica", key=f"btn_{row['job_id']}"):
                    st.info(row['description'])
                
                st.link_button("🔗 Ir a LinkedIn", row['url'])

if st.sidebar.button('🔄 Recargar Dashboard'):
    st.rerun()