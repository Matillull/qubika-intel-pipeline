import streamlit as st
import sqlite3
import pandas as pd

st.set_page_config(page_title="Qubika Lead Gen", layout="wide")
st.title("🚀 Pipeline de Inteligencia: Leads Databricks")

conn = sqlite3.connect('qubika_leads.db')
df = pd.read_sql_query("""
    SELECT c.name as Empresa, j.title as Puesto, j.savings_potential as 'Ahorro Est.', j.savings_reasoning as Evidencia, j.url
    FROM jobs j JOIN companies c ON j.company_id = c.id
    WHERE j.status = 'Analyzed'
""", conn)

st.write("Empresas detectadas en USA con potencial de modernización:")
st.dataframe(df, use_container_width=True)

if st.button('Actualizar Pipeline'):
    st.write("Ejecutando scraper y analizador...")
    # Aquí podrías llamar a las funciones, pero por ahora mostramos los datos