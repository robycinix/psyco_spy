import streamlit as st
import networkx as nx
from pyvis.network import Network
import tempfile
import json
import os

from auth_bridge import AuthBridge
from scrapers_engine import ScrapersEngine
from graph_logic import InvestigativeGraph, Person, Company, Contract, analyze_risk
from database import SafeStorage
from utils import clean_session_artifacts

# --- Streamlit Config ---
st.set_page_config(page_title="LENTE - Hub Investigativo", layout="wide", page_icon="🕵️")

# --- Constants ---
DB_PATH = "lente_storage.db"
# Only for demo, in prod prompt for key or use env var
DB_KEY = "super_secret_key_123" 

# --- Sidebar ---
st.sidebar.title("🕵️ LENTE v1.0")
menu = st.sidebar.radio("Modulo", ["Authenticazione", "Investigazione", "Grafo & Analisi", "Settings"])

if "auth_session" not in st.session_state:
    st.session_state["auth_session"] = None

# --- Modules ---

if menu == "Authenticazione":
    st.header("🔑 Auth Bridge (CIE/SPID)")
    
    portal_url = st.text_input("Portale PA Target", "https://www.telemaco.infocamere.it")
    
    if st.button("Avvia Sessione Playwright"):
        with st.spinner("In attesa di login..."):
            auth = AuthBridge(headless=False)
            session = auth.maintain_session(portal_url, timeout=60) # Short timeout for demo
            
            if session:
                st.session_state["auth_session"] = session
                st.success("Sessione Autenticata!")
                st.json(session)
            else:
                st.error("Login fallito o timeout.")

if menu == "Investigazione":
    st.header("🔍 Scraper Engine")
    
    if not st.session_state["auth_session"]:
        st.warning("Esegui prima il login nel modulo Authenticazione.")
    else:
        target_vat = st.text_input("P.IVA / CF Target")
        target_name = st.text_input("Nome Ente / Persona")
        
        if st.button("Esegui Scansione"):
            engine = ScrapersEngine(st.session_state["auth_session"])
            
            with st.spinner("Scraping in corso (Camerale, Anac, Catasto)..."):
                results = engine.run_investigation(target_vat, target_name)
                st.session_state["scan_results"] = results
                st.success("Dati estratti!")
                st.write(results)
                
                # Save to DB
                db = SafeStorage(DB_PATH, DB_KEY)
                db.save_entity(target_vat, "Company", json.dumps(results))
                db.close()

if menu == "Grafo & Analisi":
    st.header("🕸️ Graph Intelligence")
    
    if st.button("Genera Grafo Demo (Mock Data)"):
        # Instantiate Graph Logic
        inv_graph = InvestigativeGraph()
        
        # Add Mock Data simulating a Red Flag scenario
        
        # Case: Prestanome & Conflict
        p1 = Person(id="RSSMRA80", name="Mario Rossi", residence_address="Via Malaffare 10, Roma")
        p2 = Person(id="VRDLGU75", name="Luigi Verdi", residence_address="Via Malaffare 10, Roma") # Same address -> Conflict risk if roles differ
        comp1 = Company(id="IT12345", name="NewCo Srl", creation_date="2024-01-01", address="Via Roma 1")
        comp2 = Company(id="IT67890", name="OldCo Spa", creation_date="2020-05-05", address="Via Milano 2")
        
        # Contract awarded to NewCo very recently
        contract = Contract(id="CIG001", date="2024-02-01", amount=500000.0, description="Appalto X")
        
        inv_graph.add_person(p1)
        inv_graph.add_person(p2)
        inv_graph.add_company(comp1)
        inv_graph.add_company(comp2)
        inv_graph.add_contract(contract)
        
        # Relations
        inv_graph.add_relation(p1.id, comp1.id, "ADMIN_OF") # Mario -> NewCo
        inv_graph.add_relation(p1.id, comp2.id, "ADMIN_OF") # Mario -> OldCo
        inv_graph.add_relation(comp1.id, contract.id, "WINNER_OF") # NewCo creates/wins Contract
        
        # Run Logic
        inv_graph.run_cross_checks()
        
        # Analyze Risks
        risk_alerts = analyze_risk(inv_graph)
        
        if risk_alerts:
            st.error(f"Rilevati {len(risk_alerts)} Segnali di Rischio!")
            for alert in risk_alerts:
                st.write(f"**[{alert['code']}] {alert['severity']}**: {alert['description']}")
        else:
            st.success("Nessun rischio rilevato.")
            
        # Visualizzazione
        try:
            # Generate HTML file
            pyvis_net = Network(height="600px", width="100%", bgcolor="#222222", font_color="white")
            pyvis_net.from_nx(inv_graph.graph)
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as tmp:
                pyvis_net.save_graph(tmp.name)
                # Read back
                with open(tmp.name, 'r', encoding='utf-8') as f:
                    html_data = f.read()
            
            st.components.v1.html(html_data, height=620)
            
        except Exception as e:
            st.error(f"Errore visualizzazione grafo: {e}")

if menu == "Settings":
    st.header("⚙️ Impostazioni")
    if st.button("Emergency Shredding (Clear Local Data)"):
        clean_session_artifacts("./tmp")
        if os.path.exists(DB_PATH):
            from utils import secure_delete
            secure_delete(DB_PATH)
        st.success("Dati sicuri cancellati.")
