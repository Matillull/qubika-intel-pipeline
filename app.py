import streamlit as st
import sqlite3
import pandas as pd

st.set_page_config(page_title="Qubika Market Intel", layout="wide")

def load_data():
    conn = sqlite3.connect('qubika_leads.db')
    query = """
        SELECT j.id AS job_id, c.name, c.location_city, 
               j.title, j.description, j.salary, j.posted_date,
               j.savings_potential, j.savings_reasoning, j.url, j.detected_stack
        FROM jobs j JOIN companies c ON j.company_id = c.id
        WHERE j.status = 'Analyzed'
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

st.title("💼 Qubika Intelligence Pipeline")
st.markdown("### Monitor de Oportunidades: Modernización de Datos")

df = load_data()

if df.empty:
    st.warning("⚠️ No hay datos analizados. Ejecuta 'scraper.py' y luego 'analyzer.py'.")
else:
    # Sidebar con filtros
    stack_filter = st.sidebar.multiselect("Filtrar por Stack", df['detected_stack'].unique())
    if stack_filter:
        df = df[df['detected_stack'].isin(stack_filter)]

    for _, row in df.iterrows():
        with st.container(border=True):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.subheader(f"{row['name']}")
                st.write(f"📍 **{row['location_city']}** | 🕒 {row['posted_date']}")
                st.markdown(f"**Rol:** `{row['title']}`")
                # Badge de Stack
                st.info(f"🛠️ Stack Detectado: {row['detected_stack']}")

            with col2:
                # Si es un lead premium, mostramos el salario en grande
                if row['salary'] != "No especificado":
                    st.metric("Presupuesto Estimado", row['salary'])
                st.metric("Potencial de Ahorro", row['savings_potential'])

            with col3:
                st.write("**Justificación Técnica:**")
                st.caption(row['savings_reasoning'])
                
                # Expandir descripción técnica
                with st.expander("🔍 Ver Análisis de Vacante"):
                    st.write(row['description'])
                
                st.link_button("🚀 Abrir en LinkedIn", row['url'])

if st.button('🔄 Actualizar Datos'):
    st.rerun()