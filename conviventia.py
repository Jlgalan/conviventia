import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import io

logo = "Logo_Conviventia.png"
st.sidebar.image(logo, use_column_width=True)

# --- Autenticación ---
USERS = {"admin": "1234", "usuario": "pass"}

def login():
    st.sidebar.header("🔐 Iniciar Sesión")
    username = st.sidebar.text_input("Usuario")
    password = st.sidebar.text_input("Contraseña", type="password")
    if st.sidebar.button("Ingresar"):
        if username in USERS and USERS[username] == password:
            st.session_state["authenticated"] = True
            st.session_state["username"] = username
        else:
            st.sidebar.error("Credenciales incorrectas")
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

login()
if not st.session_state["authenticated"]:
    st.stop()

# --- Tema ---
st.sidebar.header("🎨 Apariencia")
theme = st.sidebar.radio("Elige un tema", ["Claro", "Oscuro"])
if theme == "Oscuro":
    st.markdown("""<style>body{background-color:#111;color:#eee;}</style>""", unsafe_allow_html=True)

# Configuración de la página
st.set_page_config(
    page_title="Análisis de Datos Excel",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Título principal
st.title(" 📊 Reportes Conviventia ")
st.markdown("---")



# Función para cargar datos
@st.cache_data
def load_data(uploaded_file):
    try:
        if uploaded_file.name.endswith('contabilidad.xlsx') or uploaded_file.name.endswith('contabilidad.xls'):
            df = pd.read_excel(uploaded_file)
            return df
        else:
            st.error("Por favor, sube un archivo Excel (contabilidad.xlsx o contabilidad.xls)")
            return None
    except Exception as e:
        st.error(f"Error al cargar el archivo: {e}")
        return None

# Sidebar para carga de archivo
st.sidebar.header("📁 Cargar Archivo Excel")
uploaded_file = st.sidebar.file_uploader(
    "Sube tu archivo Excel",
    type=['xlsx', 'xls'],
    help="Formatos soportados: .xlsx, .xls"
)

# Inicializar variables
df = None
date_columns = []
numeric_columns = []
categorical_columns = []

if uploaded_file is not None:
    # Cargar datos
    df = load_data(uploaded_file)
    
    if df is not None:
        # Mostrar información básica del dataset
        st.sidebar.success(f"✅ Archivo cargado: {uploaded_file.name}")
        st.sidebar.write(f"**Forma del dataset:** {df.shape[0]} filas × {df.shape[1]} columnas")
        
        # Identificar tipos de columnas
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]) or 'date' in col.lower() or 'fecha' in col.lower():
                date_columns.append(col)
            elif pd.api.types.is_numeric_dtype(df[col]):
                numeric_columns.append(col)
            else:
                categorical_columns.append(col)
        
        # Si no se detectan columnas de fecha automáticamente, mostrar selector
        if not date_columns:
            date_columns = df.columns.tolist()

# Main content
if df is not None:
    # Sidebar para configuraciones
    st.sidebar.header("⚙️ Configuración de Análisis")
    
    # Selector de columna de fecha para filtro temporal
    selected_date_column = st.sidebar.selectbox(
        "Selecciona la columna de fecha para filtrar:",
        date_columns,
        help="Selecciona la columna que contiene las fechas para filtrar por período"
    )
    
    # Filtro por período
    st.sidebar.header("📅 Filtro por Período")
    valid_dates = False
    if selected_date_column in df.columns:
        # Asegurar tipo datetime
        if not pd.api.types.is_datetime64_any_dtype(df[selected_date_column]):
            df[selected_date_column] = pd.to_datetime(df[selected_date_column], errors='coerce')
        # Verificar fechas válidas
        valid_date_series = df[selected_date_column].dropna()
        if not valid_date_series.empty:
            min_date = valid_date_series.min().date()
            max_date = valid_date_series.max().date()
            valid_dates = True

    if valid_dates:
        date_range = st.sidebar.date_input(
            "Selecciona el rango de fechas:",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )
        
        if len(date_range) == 2:
            start_date, end_date = date_range
            mask = (df[selected_date_column] >= pd.Timestamp(start_date)) & (df[selected_date_column] <= pd.Timestamp(end_date))
            df_filtered = df[mask].copy()
        else:
            df_filtered = df.copy()
    else:
        df_filtered = df.copy()
        st.sidebar.warning("No se encontraron fechas válidas en la columna seleccionada para filtrar")
    
    # Selector para excluir columnas del análisis
    st.sidebar.header("🗑️ Excluir Columnas del Análisis")
    
    columns_to_exclude = st.sidebar.multiselect(
        "Selecciona las columnas que deseas EXCLUIR del análisis:",
        options=df_filtered.columns.tolist(),
        default=[],
        help="Las columnas seleccionadas aquí NO se usarán en tablas, gráficos ni análisis."
    )
    
    # Determinar columnas a incluir en el análisis
    columns_to_analyze = [col for col in df_filtered.columns if col not in columns_to_exclude]
    if not columns_to_analyze:
        st.sidebar.warning("⚠️ Has excluido todas las columnas. Se restablecerán todas.")
        columns_to_analyze = df_filtered.columns.tolist()
    
    # DataFrame y listas actualizadas para el análisis
    df_analysis = df_filtered[columns_to_analyze].copy()
    numeric_cols_analysis = [col for col in numeric_columns if col in columns_to_analyze]
    categorical_cols_analysis = [col for col in categorical_columns if col in columns_to_analyze]
    date_cols_analysis = [col for col in date_columns if col in columns_to_analyze]

    # Selector de tipo de gráfico
    st.sidebar.header("📈 Tipo de Gráfico")
    chart_type = st.sidebar.selectbox(
        "Selecciona el tipo de gráfico:",
        [
            "Línea", 
            "Barras", 
            "Barras Apiladas", 
            "Dispersión", 
            "Histograma", 
            "Box Plot",
            "Pie Chart",
            "Área"
        ]
    )
    
    # Mostrar datos filtrados
    st.header("📋 Vista Previa de Datos")
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Datos Filtrados")
        st.dataframe(df_analysis.head(100), use_container_width=True)
    
    with col2:
        st.subheader("Estadísticas Descriptivas")
        if numeric_cols_analysis:
            st.dataframe(df_analysis[numeric_cols_analysis].describe(), use_container_width=True)
        else:
            st.info("No hay columnas numéricas en el análisis para mostrar estadísticas.")
    
    # Análisis y visualizaciones
    st.header("📊 Análisis Visual")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        x_axis = st.selectbox("Eje X:", df_analysis.columns.tolist())
    
    with col2:
        y_axis = st.selectbox("Eje Y:", [""] + df_analysis.columns.tolist())
    
    with col3:
        color_by = st.selectbox("Color por (opcional):", [""] + categorical_cols_analysis)
    
    # Crear gráfico según selección
    if st.button("Generar Gráfico", type="primary"):
        try:
            fig = None
            
            if chart_type == "Línea" and y_axis:
                if color_by:
                    fig = px.line(df_analysis, x=x_axis, y=y_axis, color=color_by, title=f"Gráfico de Línea: {y_axis} vs {x_axis}")
                else:
                    fig = px.line(df_analysis, x=x_axis, y=y_axis, title=f"Gráfico de Línea: {y_axis} vs {x_axis}")
            
            elif chart_type == "Barras" and y_axis:
                if color_by:
                    fig = px.bar(df_analysis, x=x_axis, y=y_axis, color=color_by, title=f"Gráfico de Barras: {y_axis} vs {x_axis}")
                else:
                    fig = px.bar(df_analysis, x=x_axis, y=y_axis, title=f"Gráfico de Barras: {y_axis} vs {x_axis}")
            
            elif chart_type == "Barras Apiladas" and y_axis and color_by:
                pivot_df = df_analysis.groupby([x_axis, color_by])[y_axis].sum().reset_index()
                fig = px.bar(pivot_df, x=x_axis, y=y_axis, color=color_by, title=f"Barras Apiladas: {y_axis} por {x_axis} y {color_by}")
            
            elif chart_type == "Dispersión" and y_axis:
                if color_by:
                    fig = px.scatter(df_analysis, x=x_axis, y=y_axis, color=color_by, title=f"Gráfico de Dispersión: {y_axis} vs {x_axis}")
                else:
                    fig = px.scatter(df_analysis, x=x_axis, y=y_axis, title=f"Gráfico de Dispersión: {y_axis} vs {x_axis}")
            
            elif chart_type == "Histograma":
                if x_axis in numeric_cols_analysis:
                    fig = px.histogram(df_analysis, x=x_axis, title=f"Histograma de {x_axis}")
                else:
                    st.warning("Selecciona una columna numérica para el histograma")
            
            elif chart_type == "Box Plot" and y_axis:
                if color_by:
                    fig = px.box(df_analysis, x=x_axis, y=y_axis, color=color_by, title=f"Box Plot: {y_axis} por {x_axis}")
                else:
                    fig = px.box(df_analysis, x=x_axis, y=y_axis, title=f"Box Plot: {y_axis} por {x_axis}")
            
            elif chart_type == "Pie Chart":
                if x_axis in categorical_cols_analysis:
                    value_counts = df_analysis[x_axis].value_counts().reset_index()
                    value_counts.columns = [x_axis, 'count']
                    fig = px.pie(value_counts, names=x_axis, values='count', title=f"Distribución de {x_axis}")
                else:
                    st.warning("Selecciona una columna categórica para el gráfico de torta")
            
            elif chart_type == "Área" and y_axis:
                if color_by:
                    fig = px.area(df_analysis, x=x_axis, y=y_axis, color=color_by, title=f"Gráfico de Área: {y_axis} vs {x_axis}")
                else:
                    fig = px.area(df_analysis, x=x_axis, y=y_axis, title=f"Gráfico de Área: {y_axis} vs {x_axis}")
            
            if fig:
                fig.update_layout(
                    height=600,
                    showlegend=True,
                    template="plotly_white"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Botón para descargar el gráfico
                col1, col2, col3 = st.columns(3)
                with col2:
                    st.download_button(
                        label="📥 Descargar Gráfico como HTML",
                        data=fig.to_html(),
                        file_name=f"grafico_{chart_type.lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                        mime="text/html"
                    )
            else:
                st.warning("Selecciona los parámetros adecuados para generar el gráfico")
                
        except Exception as e:
            st.error(f"Error al generar el gráfico: {e}")
    
    # Análisis adicionales
    st.header("🔍 Análisis Adicionales")
    
    tab1, tab2, tab3 = st.tabs(["Correlaciones", "Tendencias Temporales", "Resumen por Categorías"])
    
    with tab1:
        if len(numeric_cols_analysis) > 1:
            st.subheader("Matriz de Correlación")
            corr_matrix = df_analysis[numeric_cols_analysis].corr()
            fig_corr = px.imshow(
                corr_matrix,
                text_auto=True,
                aspect="auto",
                title="Matriz de Correlación entre Variables Numéricas"
            )
            st.plotly_chart(fig_corr, use_container_width=True)
        else:
            st.info("Se necesitan al menos 2 columnas numéricas en el análisis para mostrar correlaciones")
    
    with tab2:
        if valid_dates and selected_date_column in df_analysis.columns:
            if numeric_cols_analysis:
                st.subheader("Tendencias Temporales")
                selected_metric = st.selectbox("Selecciona métrica para tendencia:", numeric_cols_analysis)
                
                df_temporal = df_analysis.copy()
                if pd.api.types.is_datetime64_any_dtype(df_temporal[selected_date_column]):
                    df_temporal['mes'] = df_temporal[selected_date_column].dt.to_period('M')
                    monthly_trend = df_temporal.groupby('mes')[selected_metric].mean().reset_index()
                    monthly_trend['mes'] = monthly_trend['mes'].astype(str)
                    
                    fig_trend = px.line(monthly_trend, x='mes', y=selected_metric, 
                                      title=f"Tendencia Mensual de {selected_metric}")
                    st.plotly_chart(fig_trend, use_container_width=True)
                else:
                    st.info("La columna de fecha ya no está en el análisis o no es válida.")
            else:
                st.info("No hay columnas numéricas en el análisis para mostrar tendencias.")
        else:
            st.info("No hay datos de fecha válidos en el análisis para mostrar tendencias.")
    
    with tab3:
        if categorical_cols_analysis and numeric_cols_analysis:
            st.subheader("Resumen por Categorías")
            cat_col = st.selectbox("Selecciona categoría:", categorical_cols_analysis)
            num_col = st.selectbox("Selecciona métrica numérica:", numeric_cols_analysis)
            
            summary = df_analysis.groupby(cat_col)[num_col].agg(['mean', 'sum', 'count']).reset_index()
            summary.columns = [cat_col, 'Promedio', 'Total', 'Cantidad']
            
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.dataframe(summary, use_container_width=True)
            
            with col2:
                fig_summary = px.bar(summary, x=cat_col, y='Promedio', 
                                   title=f"Promedio de {num_col} por {cat_col}")
                st.plotly_chart(fig_summary, use_container_width=True)
        else:
            st.info("Selecciona al menos una columna categórica y una numérica (sin excluir ambas) para ver el resumen.")

else:
    # Pantalla de bienvenida
    st.markdown("""
    ## 👋 Bienvenido a Reportes Conviventia
    
    ### ¿Cómo usar esta aplicación?
    
    1. **📁 Sube tu archivo Excel** usando el panel lateral
    2. **📅 Selecciona el período** que deseas analizar
    3. **🗑️ Elimina las columnas que NO quieras analizar**
    4. **📈 Elige el tipo de gráfico** y configura los ejes
    5. **📊 Explora los análisis** adicionales disponibles
    
    ### Formatos soportados:
    - Archivos Excel (.xlsx, .xls)
    - Datos con columnas numéricas, categóricas y de fecha
    
    ### Características:
    - ✅ Filtrado por período de tiempo
    - ✅ Exclusión de columnas no deseadas
    - ✅ Múltiples tipos de gráficos
    - ✅ Matriz de correlación
    - ✅ Tendencias temporales
    - ✅ Resúmenes por categorías
    - ✅ Descarga de gráficos
    """)
    

# Footer
st.markdown("---")
st.markdown("Carga tu archivo Excel para comenzar el análisis")