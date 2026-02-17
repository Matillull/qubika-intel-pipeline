import streamlit as st
import sqlite3
import pandas as pd

# Configuracion de Pagina
st.set_page_config(page_title="Qubika Sales Intel", layout="wide")

# --- ESTILOS CSS PERSONALIZADOS ---
st.markdown("""
<style>
    .critical { color: #FF4B4B; font-weight: bold; }
    .high { color: #FFA500; font-weight: bold; }
    .medium { color: #00CC96; font-weight: bold; }
    .metric-card { background-color: #f0f2f6; padding: 15px; border-radius: 10px; border-left: 5px solid #4B8BBE; }
</style>
""", unsafe_allow_html=True)

def load_data():
    conn = sqlite3.connect('qubika_leads.db')
    query = """
        SELECT j.id, c.name, c.location_city, 
               j.title, j.clean_description, j.salary, j.posted_date,
               j.savings_potential, j.detected_stack, j.url,
               j.simple_explanation, j.evidence_snippet, j.gap_reasoning, 
               j.urgency_level
        FROM jobs j JOIN companies c ON j.company_id = c.id
        WHERE j.status = 'Analyzed'
        ORDER BY j.id DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

df = load_data()

# --- MAIN CONTENT ---
st.title("Qubika Market Intelligence")
st.markdown("Identificacion de ineficiencias tecnicas y oportunidades de ahorro.")
st.divider()

if df.empty:
    st.info("No hay leads. Ejecuta el scraper y el analyzer para cargar datos.")
else:
    # Metricas Globales
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Leads", len(df))
    c2.metric("Tecnologia Dominante", df['detected_stack'].mode()[0] if not df.empty else "N/A")
    c3.metric("Potencial Ahorro Promedio", "25%")

    st.divider()

    # Listado de Leads
    for i, row in df.iterrows():
        # Identificador unico para elementos de Streamlit dentro del bucle
        unique_id = f"{row['id']}_{i}"
        
        with st.container(border=True):
            
            # Encabezado
            col_info, col_kpi = st.columns([5, 2])
            
            with col_info:
                st.subheader(f"{row['name']} | {row['title']}")
                st.markdown(f"Ubicacion: {row['location_city']} · Valoración: **{row['urgency_level']}**")
            
            with col_kpi:
                st.markdown(f"**Stack Detectado:** `{row['detected_stack']}`")
                st.markdown(f"**Ahorro Estimado:** `{row['savings_potential']}`")
                # Boton directo de LinkedIn en el encabezado para acceso rapido
                st.link_button("Ver en LinkedIn", row['url'], use_container_width=True)

            # Cuerpo del Analisis (Tabs)
            tab1, tab2 = st.tabs(["Diagnostico Tecnico", "Requisitos y Skills"])
            
            with tab1:
                c_story, c_evidence = st.columns(2)
                with c_story:
                    st.markdown("#### Justificacion de Solucion")
                    st.write(row['simple_explanation'])
                    st.markdown(f"**Gap detectado:** {row['gap_reasoning']}")
                
                with c_evidence:
                    st.markdown("#### Stack tecnologico (evidencia)")
                    stacks_ev = row['evidence_snippet'].strip()
                    if stacks_ev:
                        st.markdown("**" + stacks_ev + "**")
                    else:
                        st.caption("No se detecto stack especifico.")
                    if row['salary'] != "No especificado":
                        st.caption(f"Presupuesto detectado (Salario): {row['salary']}")

            with tab2:
                st.text_area(
                    "Requisitos, hard skills y soft skills",
                    row['clean_description'],
                    height=200,
                    key=f"txt_{unique_id}"
                )

# Boton de refresco en la barra lateral
if st.sidebar.button("Refrescar Base de Datos"):
    st.rerun()