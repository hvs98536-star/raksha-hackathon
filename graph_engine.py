"""
Fraud Network Graph engine.

Blueprint Section 7/8: Neo4j entity linking + GraphSAGE, with the blueprint's own
fallback noted in Section 8: "For hackathon, even non-ML graph community-detection
(Louvain) is a credible, fast-to-build alternative." We build the graph in-process
with networkx from the FraudEntity/FraudLink tables (same schema as Section 11's
ER diagram) and run Louvain community detection to surface fraud rings/clusters -
no external graph database process required for the demo.
"""
import networkx as nx
from sqlalchemy.orm import Session
from app import models

try:
    from networkx.algorithms.community import louvain_communities
    HAVE_LOUVAIN = True
except ImportError:  # older networkx fallback
    from networkx.algorithms.community import greedy_modularity_communities as louvain_communities
    HAVE_LOUVAIN = True


def build_graph(db: Session) -> nx.Graph:
    g = nx.Graph()
    for entity in db.query(models.FraudEntity).all():
        g.add_node(entity.entity_id, type=entity.entity_type, report_count=entity.report_count)
    for link in db.query(models.FraudLink).all():
        if link.entity_id_a in g and link.entity_id_b in g:
            g.add_edge(link.entity_id_a, link.entity_id_b, relationship_type=link.relationship_type)
    return g


def get_graph_payload(db: Session) -> dict:
    g = build_graph(db)
    nodes = [
        {"id": n, "type": d.get("type", "unknown"), "report_count": d.get("report_count", 1)}
        for n, d in g.nodes(data=True)
    ]
    edges = [
        {"source": u, "target": v, "relationship_type": d.get("relationship_type", "linked")}
        for u, v, d in g.edges(data=True)
    ]

    clusters = {}
    if g.number_of_nodes() > 0:
        try:
            communities = louvain_communities(g, seed=42) if HAVE_LOUVAIN else []
        except Exception:
            communities = [set(c) for c in nx.connected_components(g)]
        for idx, community in enumerate(communities):
            if len(community) >= 2:  # only report actual rings, not isolated nodes
                clusters[f"ring_{idx + 1}"] = sorted(community)

    return {"nodes": nodes, "edges": edges, "clusters": clusters}


def get_entity_neighbors(db: Session, entity_id: str) -> dict:
    g = build_graph(db)
    if entity_id not in g:
        return {"entity_id": entity_id, "neighbors": []}
    neighbors = [
        {"entity_id": n, "type": g.nodes[n].get("type"), "relationship_type": g.edges[entity_id, n].get("relationship_type")}
        for n in g.neighbors(entity_id)
    ]
    return {"entity_id": entity_id, "neighbors": neighbors}
