import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import datetime

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Master Sales Command v16", page_icon="💎", layout="wide")

# --- ESTILOS CSS ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: #F4F6F9; color: #2C3E50; }
    .metric-card { background-color: #FFFFFF; border-radius: 12px; padding: 15px; border: 1px solid #E5E8EB; box-shadow: 0 2px 4px rgba(0,0,0,0.05); text-align: center; }
    .alert-box { padding: 15px; border-radius: 8px; margin-bottom: 15px; font-weight: 500; }
    .alert-danger { background-color: #FDEDEC; border-left: 5px solid #E74C3C; color: #C0392B; }
    .alert-warning { background-color: #FFF3CD; border-left: 5px solid #FFC107; color: #856404; }
    .alert-success { background-color: #EAFAF1; border-left: 5px solid #2ECC71; color: #27AE60; }
    </style>
    """, unsafe_allow_html=True)

# --- CARGA DE DATOS INTELIGENTE (VENTA Y PREVENTA) ---
@st.cache_data
def load_data(uploaded_files):
    if not uploaded_files: return None, None
    
    list_ventas = []
    list_preventas = []
    
    for file in uploaded_files:
        try:
            # Detección de tipo de archivo
            if file.name.endswith('.csv'):
                try: preview = pd.read_csv(file, nrows=5, header=None, sep=None, engine='python')
                except: preview = pd.read_csv(file, nrows=5, header=None)
            else: preview = pd.read_excel(file, nrows=5, header=None)
            
            header_row = 0
            file_type = 'unknown'
            
            for i, row in preview.iterrows():
                row_str = row.astype(str).str.lower().tolist()
                # Identificar si es venta o preventa por las columnas
                if 'fecha' in row_str and 'preventaid' in row_str: 
                    header_row = i
                    file_type = 'venta'
                    break
                elif 'nro preventa' in row_str or 'nropreventa' in row_str:
                    header_row = i
                    file_type = 'preventa'
                    break
                elif 'fecha' in row_str:
                    header_row = i
                    file_type = 'venta' # Asumimos venta por defecto si tiene fecha
                    break
            
            # Leer archivo completo
            file.seek(0)
            if file.name.endswith('.csv'):
                try: df_temp = pd.read_csv(file, skiprows=header_row)
                except: 
                    file.seek(0)
                    df_temp = pd.read_csv(file, sep=';', skiprows=header_row)
            else: df_temp = pd.read_excel(file, skiprows=header_row)
            
            df_temp.columns = df_temp.columns.str.strip().str.lower()
            
            if file_type == 'venta' and 'fecha' in df_temp.columns:
                list_ventas.append(df_temp)
            elif file_type == 'preventa' and 'fecha' in df_temp.columns:
                list_preventas.append(df_temp)
                
        except: continue

    # Procesar Ventas
    df_v = None
    if list_ventas:
        df_v = pd.concat(list_ventas, ignore_index=True).drop_duplicates()
        df_v['fecha'] = pd.to_datetime(df_v['fecha'], format='%d/%m/%Y', dayfirst=True, errors='coerce')
        
        if 'montofinal' in df_v.columns: df_v['monto_real'] = df_v['montofinal']
        elif 'monto' in df_v.columns: df_v['monto_real'] = df_v['monto']
        else: df_v['monto_real'] = 0
        
        col_id = 'ventaid' if 'ventaid' in df_v.columns else df_v.columns[0]
        df_v['id_transaccion'] = df_v[col_id]
        
        cat_map = {
            'JOSE CARLOS MENDOZA MENDOZA': '1. MAYORISTAS', 'KEVIN  COLODRO VACA': '1. MAYORISTAS',
            'MARCIA MARAZ MONTAÑO': '1. MAYORISTAS', 'ABDY JOSE RUUD': '1. MAYORISTAS',
            'MARIBEL ROLLANO CHOQUE': '2. PERIFERIA', 'RAFAEL SARDAN SALAZAR': '3. FARMACIAS',
            'LUIS PABLO LOPEZ NEGRETE': '4. INSTITUCIONAL', 'JAVIER JUSTINIANO GOMEZ': '5. PARETOS TDB'
        }
        df_v['canal'] = df_v['vendedor'].map(cat_map).fillna('6. RUTA TDB')
        df_v['semana_anio'] = df_v['fecha'].dt.isocalendar().week

    # Procesar Preventas
    df_p = None
    if list_preventas:
        df_p = pd.concat(list_preventas, ignore_index=True).drop_duplicates()
        df_p['fecha'] = pd.to_datetime(df_p['fecha'], format='%d/%m/%Y', dayfirst=True, errors='coerce')
        
        if 'monto final' in df_p.columns: df_p['monto_pre'] = df_p['monto final']
        elif 'monto' in df_p.columns: df_p['monto_pre'] = df_p['monto']
        else: df_p['monto_pre'] = 0
        
        if 'nro preventa' in df_p.columns: df_p['id_cruce'] = df_p['nro preventa']
        elif 'nropreventa' in df_p.columns: df_p['id_cruce'] = df_p['nropreventa']
        
    return df_v, df_p

# --- INTERFAZ ---
with st.sidebar:
    st.title("💎 Master Dashboard v16")
    st.info("Sube AQUÍ archivos de Venta y Preventa.")
    files = st.file_uploader("Datos", accept_multiple_files=True)
    st.markdown("---")
    st.header("🎯 Metas")
    meta = st.number_input("Objetivo Mensual ($)", value=2500000, step=100000)

if files:
    df_v, df_p = load_data(files)
    
    if df_v is not None:
        sel_canal = st.multiselect("Filtro Canal", df_v['canal'].unique(), default=df_v['canal'].unique())
        dff = df_v[df_v['canal'].isin(sel_canal)]
        
        # KPIs Globales
        tot = dff['monto_real'].sum()
        trx = dff['id_transaccion'].nunique()
        cobertura = dff['cliente'].nunique()
        ticket = tot/trx if trx>0 else 0
        
        # HEADER
        c1, c2 = st.columns([1, 2])
        with c1:
            fig_gauge = go.Figure(go.Indicator(
                mode = "gauge+number+delta", value = tot,
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Progreso Meta", 'font': {'size': 14}},
                delta = {'reference': meta, 'increasing': {'color': "green"}},
                gauge = {'axis': {'range': [None, meta*1.2]}, 'bar': {'color': "#2C3E50"}, 'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': meta}}))
            fig_gauge.update_layout(height=200, margin=dict(t=30,b=10,l=30,r=30))
            st.plotly_chart(fig_gauge, use_container_width=True)
        with c2:
            st.markdown("<br>", unsafe_allow_html=True)
            k1, k2, k3 = st.columns(3)
            k1.metric("Ventas Totales", f"${tot:,.0f}")
            k2.metric("Cobertura", f"{cobertura} Clientes")
            k3.metric("Ticket Promedio", f"${ticket:,.0f}")
            
            if df_p is not None:
                tot_pre = df_p['monto_pre'].sum()
                caida = tot_pre - tot
                pct_caida = (caida / tot_pre) * 100 if tot_pre > 0 else 0
                st.markdown(f'<div class="alert-box alert-warning">📉 <b>FILL RATE:</b> Rechazo de ${caida:,.0f} ({pct_caida:.1f}% de preventa).</div>', unsafe_allow_html=True)

        st.markdown("---")

        # --- AQUI ESTÁN LAS 7 PESTAÑAS ---
        tabs = st.tabs(["📉 Análisis Caída", "🎮 Simulador", "📈 Estrategia", "💳 Finanzas", "👥 Clientes 360", "🔍 Auditoría", "🧠 Inteligencia"])
        
        # 1. ANÁLISIS CAÍDA
        with tabs[0]:
            if df_p is not None:
                st.header("📉 Análisis de Eficiencia Logística")
                ven_g = dff.groupby('preventaid')['monto_real'].sum().reset_index()
                pre_g = df_p.groupby('id_cruce')['monto_pre'].sum().reset_index()
                merge_df = pd.merge(pre_g, ven_g, left_on='id_cruce', right_on='preventaid', how='left').fillna(0)
                merge_df['caida'] = merge_df['monto_pre'] - merge_df['monto_real']
                merge_df['status'] = merge_df.apply(lambda x: 'Entregado' if x['caida'] <= 1 else ('Rechazo Total' if x['monto_real'] < 1 else 'Rechazo Parcial'), axis=1)
                
                c_f1, c_f2 = st.columns(2)
                with c_f1:
                    st.plotly_chart(px.pie(merge_df, names='status', values='monto_pre', title="Estatus Pedidos", color_discrete_sequence=['#2ECC71', '#E74C3C', '#F1C40F']), use_container_width=True)
                with c_f2:
                    merge_detail = pd.merge(df_p, ven_g, left_on='id_cruce', right_on='preventaid', how='left').fillna(0)
                    merge_detail['caida_val'] = merge_detail['monto_pre'] - merge_detail['monto_real']
                    drop_vend = merge_detail.groupby('vendedor')['caida_val'].sum().sort_values(ascending=False).head(10).reset_index()
                    st.plotly_chart(px.bar(drop_vend, x='caida_val', y='vendedor', orientation='h', title="Vendedores con más Caída ($)", color='caida_val', color_continuous_scale='Reds'), use_container_width=True)
                
                st.subheader("Productos No Entregados (Quiebres)")
                st.dataframe(merge_detail.groupby('producto')['caida_val'].sum().sort_values(ascending=False).head(10))
            else:
                st.warning("Carga el archivo de Preventas para ver este análisis.")

        # 2. SIMULADOR
        with tabs[1]:
            st.header("🎮 Simulador de Cierre")
            col_sim_input, col_sim_res = st.columns([1, 2])
            with col_sim_input:
                st.markdown('<div class="metric-card"><h5>🎛️ Ajustes</h5>', unsafe_allow_html=True)
                days_left = max(0, 30 - df_v['fecha'].max().day)
                st.info(f"Días restantes: {days_left}")
                delta_ticket = st.slider("Subir Ticket (%)", 0, 50, 0)
                delta_clientes = st.slider("Subir Cobertura (%)", 0, 50, 0)
                st.markdown('</div>', unsafe_allow_html=True)
            with col_sim_res:
                daily_avg = tot / df_v['fecha'].max().day
                proj_natural = tot + (daily_avg * days_left)
                proj_sim = tot + (daily_avg * (1+delta_ticket/100) * (1+delta_clientes/100) * days_left)
                m1, m2, m3 = st.columns(3)
                m1.metric("Cierre Natural", f"${proj_natural:,.0f}")
                m2.metric("Cierre Simulado", f"${proj_sim:,.0f}", delta=f"+${proj_sim-proj_natural:,.0f}")
                m3.metric("vs Meta", f"${proj_sim - meta:,.0f}")

        # 3. ESTRATEGIA
        with tabs[2]:
            c_m1, c_m2 = st.columns([2, 1])
            with c_m1:
                daily = dff.groupby('fecha').agg({'monto_real':'sum', 'id_transaccion':'nunique'}).reset_index()
                fig_combo = go.Figure()
                fig_combo.add_trace(go.Bar(x=daily['fecha'], y=daily['monto_real'], name='Venta ($)', marker_color='#95A5A6'))
                fig_combo.add_trace(go.Scatter(x=daily['fecha'], y=daily['id_transaccion'], name='Tickets', yaxis='y2', line=dict(color='#3498DB', width=3)))
                fig_combo.update_layout(yaxis2=dict(overlaying='y', side='right'), plot_bgcolor='white', height=400, title="Venta vs Tráfico")
                st.plotly_chart(fig_combo, use_container_width=True)
            with c_m2:
                sun_df = dff.groupby(['canal', 'vendedor'])['monto_real'].sum().reset_index()
                st.plotly_chart(px.sunburst(sun_df, path=['canal', 'vendedor'], values='monto_real', color='monto_real', color_continuous_scale='Blues'), use_container_width=True)

        # 4. FINANZAS
        with tabs[3]:
            pay = dff.groupby('tipopago')['monto_real'].sum().reset_index()
            cp1, cp2 = st.columns(2)
            with cp1:
                st.plotly_chart(px.pie(pay, values='monto_real', names='tipopago', title="Mix Cobranza"), use_container_width=True)
            with cp2:
                st.write("Ranking Crédito")
                cred_df = dff[dff['tipopago'].str.contains('Crédito', case=False, na=False)]
                if not cred_df.empty:
                    st.dataframe(cred_df.groupby('vendedor')['monto_real'].sum().sort_values(ascending=False).head(10), use_container_width=True)

        # 5. CLIENTES
        with tabs[4]:
            cc1, cc2 = st.columns([1, 2])
            with cc1:
                sel_cl = st.selectbox("Buscar Cliente:", sorted(dff['cliente'].unique()))
                if sel_cl:
                    c_dat = dff[dff['cliente'] == sel_cl]
                    c_tot = c_dat['monto_real'].sum()
                    # Cálculo Frecuencia Semanal
                    weeks = c_dat['semana_anio'].nunique()
                    freq = c_dat['id_transaccion'].nunique() / weeks if weeks > 0 else 0
                    st.info(f"{sel_cl}")
                    st.metric("Total", f"${c_tot:,.0f}")
                    st.metric("Frecuencia", f"{freq:.1f} /sem")
            with cc2:
                if sel_cl:
                    top_p = c_dat.groupby('producto')['monto_real'].sum().sort_values(ascending=False).head(10).reset_index()
                    st.plotly_chart(px.bar(top_p, x='monto_real', y='producto', orientation='h', title="Top Productos Cliente"), use_container_width=True)
            
            st.markdown("#### 🚨 Alerta de Fuga")
            w1_end = df_v['fecha'].min() + datetime.timedelta(days=7)
            w_last = df_v['fecha'].max() - datetime.timedelta(days=7)
            churn = list(set(dff[dff['fecha'] <= w1_end]['cliente'].unique()) - set(dff[dff['fecha'] >= w_last]['cliente'].unique()))
            st.dataframe(dff[dff['cliente'].isin(churn)].groupby('cliente')['monto_real'].sum().sort_values(ascending=False).head(10), use_container_width=True)

        # 6. AUDITORÍA (RECUPERADA)
        with tabs[5]:
            st.subheader("🕵️ Mapa de Oportunidades (Gaps)")
            if 'jerarquia1' in dff.columns: cat = 'jerarquia1'
            else: cat = 'categoria'
            pivot = dff.groupby(['vendedor', cat])['monto_real'].sum().reset_index().pivot(index='vendedor', columns=cat, values='monto_real').fillna(0)
            st.plotly_chart(px.imshow(pivot, text_auto='.2s', aspect="auto", color_continuous_scale='Blues'), use_container_width=True)

        # 7. INTELIGENCIA
        with tabs[6]:
            st.subheader("🧠 Recomendador")
            sel_p = st.selectbox("Si lleva...", dff.groupby('producto')['monto_real'].sum().sort_values(ascending=False).head(50).index)
            if sel_p:
                txs = dff[dff['producto'] == sel_p]['id_transaccion'].unique()
                sub = dff[dff['id_transaccion'].isin(txs)]
                sub = sub[sub['producto'] != sel_p]
                if not sub.empty:
                    st.success("Ofrécele:")
                    st.table(sub.groupby('producto')['id_transaccion'].nunique().sort_values(ascending=False).head(5))

else:
    st.info("👈 Sube tus archivos VENTA + PREVENTA en la barra lateral.")