import re
import sqlite3

DB_NAME = "qubika_leads.db"

# --- MATRIZ TÉCNICA DE MODERNIZACIÓN (alineada con servicios Qubika) ---
# Estructura: tecnologia -> stack, pain (legacy/costos/escalabilidad), pitch Qubika, roi, conclusion_lead
# Prioridad: las claves se evalúan en orden; poner primero las más específicas (ej. "sql server" antes de "sql").
TECH_DATABASE = [
    # --- LEGACY: alto impacto en costos y escalabilidad ---
    ("oracle", {
        "stack": "Legacy Oracle",
        "pain": "Software legacy con licenciamiento costoso y hardware on-premise que limita escalabilidad.",
        "pitch": "Migración a arquitecturas cloud-native (AWS/Azure/GCP) y modernización de datos.",
        "roi": "60% reducción TCO",
        "conclusion_lead": "Empresa con base legacy; Qubika puede reducir costos y mejorar escalabilidad mediante migración e integración."
    }),
    ("sql server", {
        "stack": "SQL Server On-Prem",
        "pain": "Sistemas legacy con deuda técnica y costos altos de mantenimiento; escalabilidad limitada.",
        "pitch": "Modernización de bases de datos y migración a Azure/AWS.",
        "roi": "50% ahorro en mantenimiento",
        "conclusion_lead": "Stack on-premise; oportunidad de ahorro y eficiencia con servicios de nube e integración de Qubika."
    }),
    ("mainframe", {
        "stack": "Mainframe / Legacy",
        "pain": "Infraestructura legacy muy costosa y difícil de escalar; procesos manuales o rígidos.",
        "pitch": "Integración de sistemas complejos y modernización hacia cloud o híbrido.",
        "roi": "40-60% reducción costos operativos",
        "conclusion_lead": "Legacy crítico; Qubika puede ofrecer integración y modernización con ahorro sustancial."
    }),
    ("sap", {
        "stack": "SAP / ERP Legacy",
        "pain": "Sistemas ERP legacy que dificultan integración con datos y analytics; costos de licencia y soporte.",
        "pitch": "Integración de sistemas (SAP con data lakes, BI, IA) y optimización de procesos.",
        "roi": "30% mejora en eficiencia de procesos",
        "conclusion_lead": "Necesidad de conectar ERP con datos e IA; Qubika especialista en integración y datos."
    }),
    ("teradata", {
        "stack": "Teradata / Legacy DWH",
        "pain": "Data warehouse legacy caro y con límites de escalabilidad y flexibilidad.",
        "pitch": "Migración a cloud (Snowflake, BigQuery, etc.) y modernización de pipelines.",
        "roi": "50% ahorro en licencias y mejor escalabilidad",
        "conclusion_lead": "DWH legacy; claro candidato a modernización de datos y ahorro con Qubika."
    }),
    # --- NUBE Y DATOS: optimización de costos y eficiencia ---
    ("snowflake", {
        "stack": "Snowflake",
        "pain": "Consumo ineficiente de créditos y falta de políticas de auto-suspend; impacto directo en costos.",
        "pitch": "Optimización FinOps, auditoría de consultas y gobernanza para reducir facturación.",
        "roi": "30% ahorro mensual",
        "conclusion_lead": "Ya en nube; Qubika puede optimizar costos y eficiencia con datos y mejores prácticas."
    }),
    ("databricks", {
        "stack": "Databricks/Spark",
        "pain": "Costos elevados de cómputo y clusters mal dimensionados; afecta escalabilidad y presupuesto.",
        "pitch": "Tuning de jobs Spark, instancias spot y arquitectura de datos optimizada.",
        "roi": "40% mejora en performance y costos",
        "conclusion_lead": "Uso intensivo de datos; oportunidad de ahorro y eficiencia con servicios de datos y IA de Qubika."
    }),
    ("spark", {
        "stack": "Apache Spark",
        "pain": "Pipelines complejos con dificultad de escalar y latencia; costos operativos elevados.",
        "pitch": "Modernización de arquitectura, clusters optimizados y observabilidad (DataOps).",
        "roi": "25% ahorro operativo",
        "conclusion_lead": "Stack de datos pesado; mejora de eficiencia y escalabilidad con expertise de Qubika."
    }),
    ("redshift", {
        "stack": "Amazon Redshift",
        "pain": "Clusters fijos y consultas costosas; escalabilidad limitada sin redimensionar.",
        "pitch": "Optimización de consultas, FinOps y posible migración a soluciones serverless.",
        "roi": "25-35% ahorro en costos AWS",
        "conclusion_lead": "Datos en AWS; Qubika puede reducir costos y mejorar arquitectura de datos."
    }),
    ("bigquery", {
        "stack": "Google BigQuery",
        "pain": "Costos por consulta y almacenamiento; necesidad de gobernanza y optimización.",
        "pitch": "Optimización de consultas, particionado y estrategia FinOps en GCP.",
        "roi": "20-30% ahorro",
        "conclusion_lead": "Datos en GCP; oportunidad de ahorro y mejores prácticas con Qubika."
    }),
    # --- ORQUESTACIÓN Y PROCESOS (mejora de eficiencia) ---
    ("airflow", {
        "stack": "Orquestación (Airflow)",
        "pain": "Pipelines frágiles, falta de linaje y procesos que podrían automatizarse mejor.",
        "pitch": "DataOps, refactorización de DAGs y automatización para mayor estabilidad.",
        "roi": "15% mejora en productividad",
        "conclusion_lead": "Procesos de datos que pueden mejorarse; Qubika puede aportar eficiencia y automatización."
    }),
    ("dbt", {
        "stack": "dbt / Transformaciones",
        "pain": "Modelos de datos que pueden optimizarse; necesidad de documentación y pruebas.",
        "pitch": "Mejores prácticas en transformaciones, testing y documentación (DataOps).",
        "roi": "15-20% mejora en calidad y velocidad",
        "conclusion_lead": "Stack moderno de datos; Qubika puede elevar calidad y eficiencia del pipeline."
    }),
    # --- IA Y PROCESOS MEJORABLES ---
    ("machine learning", {
        "stack": "Machine Learning / IA",
        "pain": "Modelos o procesos que pueden automatizarse o mejorarse con IA; integración con datos.",
        "pitch": "Desarrollo de soluciones de IA/ML e integración con datos y aplicaciones.",
        "roi": "Mejora de eficiencia y automatización",
        "conclusion_lead": "Uso de IA/datos; Qubika puede ampliar capacidades con IA y datos inteligentes."
    }),
    ("etl", {
        "stack": "ETL / Pipelines de datos",
        "pain": "Procesos ETL manuales o legacy que consumen tiempo y limitan escalabilidad.",
        "pitch": "Automatización, integración de sistemas y modernización de pipelines.",
        "roi": "20-30% ahorro en tiempo y errores",
        "conclusion_lead": "Procesos de datos que pueden automatizarse; Qubika puede ofrecer ahorro y eficiencia."
    }),
    # --- GENÉRICO LEGACY (fallback) ---
    ("legacy", {
        "stack": "Sistemas Legacy",
        "pain": "Tecnología heredada con impacto en costos, mantenimiento y escalabilidad.",
        "pitch": "Modernización, integración de sistemas y migración a cloud.",
        "roi": "Ahorro y mejora de escalabilidad",
        "conclusion_lead": "Evidencia de legacy; potencial de ahorro y eficiencia con servicios de Qubika."
    }),
]

def find_stacks_in_text(description):
    """Devuelve solo los nombres de stack detectados en el texto (evidencia = stacks)."""
    desc_lower = description.lower()
    found = []
    seen_stacks = set()
    for key, data in TECH_DATABASE:
        if key in desc_lower:
            stack_name = data["stack"]
            if stack_name not in seen_stacks:
                seen_stacks.add(stack_name)
                found.append(stack_name)
    return ", ".join(found) if found else ""


def _urgency_for_key(key):
    """Urgencia según tipo de tecnología: legacy = prioridad, nube cara = crítica."""
    if key in ["oracle", "sql server", "mainframe", "sap", "teradata", "legacy"]:
        return "High"   # Migración / legacy
    if key in ["snowflake", "databricks"]:
        return "Critical"  # Fuga de dinero en nube
    return "Medium"


# --- SCORING DE LEAD (señales de transformación vs mantenimiento) ---
# Basado en: cloud migration, modernización, AI/ML = fuerte; solo mantenimiento = red flag
SIGNALS_POSITIVE = [
    ("cloud migration", 20), ("moderniz", 20), ("modernizing legacy", 20),
    ("scaling data", 15), ("build data platform", 15), ("data lake", 15),
    ("real-time processing", 15), ("machine learning", 20), ("ml pipeline", 20),
    ("from scratch", 15), ("greenfield", 15), ("fast-paced", 10), ("rapid growth", 10),
    ("transform", 15), ("data platform", 10), ("snowflake", 10), ("databricks", 10),
    ("spark", 8), ("kafka", 8), ("terraform", 8), ("kubernetes", 8),
]
SIGNALS_NEGATIVE = [
    ("maintain existing etl", -20), ("support legacy", -20), ("routine reporting", -15),
    ("maintain existing", -15), ("support existing", -10),
]

def _lead_score(description):
    """Puntos por señales de transformación; negativo por solo mantenimiento. 0-100."""
    if not description:
        return 50
    lower = description.lower()
    score = 50
    for phrase, points in SIGNALS_POSITIVE:
        if phrase in lower:
            score += points
    for phrase, points in SIGNALS_NEGATIVE:
        if phrase in lower:
            score += points
    return max(0, min(100, score))

def _score_to_tier(score):
    """Convierte score en valoración de lead."""
    if score >= 65:
        return "Prioritario"
    if score >= 45:
        return "Potencial"
    if score >= 25:
        return "Medio"
    return "Débil"


def analyze_lead_logic(description):
    desc_lower = description.lower()

    stack = "Modern Data Stack"
    savings = "15% (Eficiencia general)"
    justification = "Optimizacion de flujos de datos y arquitectura."
    evidence = find_stacks_in_text(description)
    if not evidence:
        evidence = ""
    gap_reasoning = "Stack genérico; oportunidad de mejora en datos e integración."
    urgency = "Low"

    for key, data in TECH_DATABASE:
        if key in desc_lower:
            stack = data["stack"]
            savings = data["roi"]
            if not evidence:
                evidence = stack
            urgency_tech = _urgency_for_key(key)

            # Justificación: evidencias (stack) -> conclusión (lead) -> ahorro/mejora
            justification = (
                f"En la oferta se requiere experiencia con **{stack}**. "
                f"Eso indica: {data['pain']} "
                f"Qubika puede ayudar mediante: {data['pitch']} "
                f"Oportunidad de ahorro o mejora: **{savings}**."
            )
            # Resumen corto: por qué es lead y por dónde el ahorro/mejora
            gap_reasoning = (
                f"{data['conclusion_lead']} "
                f"Ahorro o mejora esperada: {savings}."
            )
            urgency = urgency_tech
            break

    # Valoración por señales (transformación vs mantenimiento)
    score = _lead_score(description)
    tier = _score_to_tier(score)
    urgency = tier  # Prioridad final = valoración de lead
    gap_reasoning = (gap_reasoning or "") + f" Valoración: **{tier}** (score {score}: señales de transformación en la oferta)."
    return stack, savings, justification, evidence, gap_reasoning, urgency

def run_analysis():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT id, title, description FROM jobs WHERE status = 'Pending'")
    jobs = cursor.fetchall()

    if not jobs:
        print("Caja de entrada vacia. No hay leads para analizar.")
        conn.close()
        return

    print(f"Iniciando analisis tecnico de {len(jobs)} registros...")

    for j_id, title, raw_desc in jobs:
        try:
            stack, savings, justification, evidence, gap_reasoning, urgency = analyze_lead_logic(raw_desc)

            cursor.execute('''
                UPDATE jobs SET 
                    detected_stack=?, 
                    savings_potential=?, 
                    simple_explanation=?, 
                    evidence_snippet=?,
                    gap_reasoning=?,
                    urgency_level=?,
                    status='Analyzed'
                WHERE id=?
            ''', (stack, savings, justification, evidence, gap_reasoning, urgency, j_id))
            
            print(f"Procesado ID {j_id}: Stack {stack} | Urgencia: {urgency}")
            
        except Exception as e:
            print(f"Error en ID {j_id}: {e}")

    conn.commit()
    conn.close()
    print("Analisis finalizado exitosamente.")

if __name__ == "__main__":
    run_analysis()