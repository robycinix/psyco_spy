from datetime import datetime, timedelta
from typing import List, Dict, Any
import networkx as nx
from pyvis.network import Network
from pydantic import BaseModel, Field

# --- Graph Models ---

class Person(BaseModel):
    id: str # Fiscal Code
    name: str # Full Name
    residence_address: str = ""

class Company(BaseModel):
    id: str # VAT / Tax Code
    name: str
    creation_date: datetime
    address: str = ""

class Contract(BaseModel):
    id: str # CIG
    date: datetime
    amount: float
    description: str

class Property(BaseModel):
    id: str # Cadastral ID
    address: str
    details: str

# --- Graph Logic ---

class InvestigativeGraph:
    def __init__(self):
        self.graph = nx.MultiDiGraph()

    def add_person(self, person: Person):
        self.graph.add_node(person.id, type="Person", **person.model_dump())

    def add_company(self, company: Company):
        # Convert datetime to string for serialization if needed, or keep object
        data = company.model_dump()
        self.graph.add_node(company.id, type="Company", **data)

    def add_contract(self, contract: Contract):
        data = contract.model_dump()
        self.graph.add_node(contract.id, type="Contract", **data)

    def add_property(self, prop: Property):
        self.graph.add_node(prop.id, type="Property", **prop.model_dump())

    def add_relation(self, source_id: str, target_id: str, relation_type: str, weight: float = 1.0):
        self.graph.add_edge(source_id, target_id, relation_type=relation_type, weight=weight)

    def normalize_address(self, address: str) -> str:
        """
        Simple normalization for address string matching.
        In production, use a geocoder or library like postal-address.
        """
        if not address:
            return ""
        return address.lower().strip().replace("via ", "").replace("piazza ", "").replace(",", "")

    def run_cross_checks(self):
        """
        Creates implicit edges based on data analysis (e.g., CO-LOCATION).
        """
        nodes = list(self.graph.nodes(data=True))
        
        # Check addresses
        address_map = {}
        for node_id, data in nodes:
            addr = data.get("address") or data.get("residence_address")
            if addr:
                norm_addr = self.normalize_address(addr)
                if norm_addr:
                    if norm_addr not in address_map:
                        address_map[norm_addr] = []
                    address_map[norm_addr].append(node_id)
        
        # Create CO-LOCATION edges
        for addr, node_ids in address_map.items():
            if len(node_ids) > 1:
                # Create edges between all pairs
                for i in range(len(node_ids)):
                    for j in range(i + 1, len(node_ids)):
                        self.add_relation(node_ids[i], node_ids[j], "CO-LOCATION", weight=0.5)

    def export_html(self, output_file="graph.html"):
        net = Network(notebook=True, width="100%", height="700px", bgcolor="#222222", font_color="white")
        net.from_nx(self.graph)
        net.show(output_file)

# --- Red Flag System ---

def analyze_risk(graph_wrapper: InvestigativeGraph) -> List[Dict]:
    """
    Executes risk analysis algorithms on the graph.
    """
    alerts = []
    G = graph_wrapper.graph
    
    # 1. Flag_NewCo: Company created < 180 days before Contract date
    for node, data in G.nodes(data=True):
        if data.get("type") == "Contract":
            contract_date = data.get("date")
            # Find predecessors (Winner of contract)
            # Usually Contract -> Winner (Company) relationship might go Company -(WINNER_OF)-> Contract
            # Let's assume Company -(WINNER_OF)-> Contract
            predecessors = G.predecessors(node)
            for pred in predecessors:
                pred_data = G.nodes[pred]
                if pred_data.get("type") == "Company":
                    creation_date = pred_data.get("creation_date")
                    if creation_date and contract_date:
                        delta = (contract_date - creation_date).days
                        if 0 <= delta < 180:
                            alerts.append({
                                "code": "RED_FLAG_NEWCO",
                                "severity": "HIGH",
                                "description": f"Company {pred_data.get('name')} won contract {data.get('id')} only {delta} days after creation."
                            })

    # 2. Flag_Prestanome: Person has > 5 ADMIN_OF edges to different companies
    for node, data in G.nodes(data=True):
        if data.get("type") == "Person":
            admin_edges = 0
            for neighbor in G.neighbors(node):
                edges = G.get_edge_data(node, neighbor)
                for k, v in edges.items():
                    if v.get("relation_type") == "ADMIN_OF":
                        admin_edges += 1
            
            if admin_edges > 5:
                alerts.append({
                    "code": "RED_FLAG_PRESTANOME",
                    "severity": "MEDIUM",
                    "description": f"Person {data.get('name')} is admin of {admin_edges} companies."
                })

    # 3. Flag_Conflict: Person A (Shareholder/Admin) and Person B (Public Official/Resp. Ente) share address
    # This requires specific labelling of "Public Official" which we might infer or must be tagged.
    # Assuming we have a 'CO-LOCATION' edge generated by run_cross_checks
    # And we need to check the roles of the people involved.
    
    # For this snippet, let's look for CO-LOCATION between any Person nodes where one might be a simple citizen and other is linked to a 'PublicBody' (not defined yet, simplifying logic)
    # Simplified: Just alert on any CO-LOCATION for now to demonstrate logic
    for u, v, data in G.edges(data=True):
        if data.get("relation_type") == "CO-LOCATION":
            # Check types
            type_u = G.nodes[u].get("type")
            type_v = G.nodes[v].get("type")
            name_u = G.nodes[u].get("name")
            name_v = G.nodes[v].get("name")
            
            alerts.append({
                "code": "INFO_CO_LOCATION",
                "severity": "LOW",
                "description": f"{name_u} and {name_v} share the same address."
            })

    return alerts
