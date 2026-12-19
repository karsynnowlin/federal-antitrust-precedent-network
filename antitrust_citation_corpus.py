"""
Federal Antitrust Precedent Citation Graph & Appellate Deference Analyzer
Author: Karsyn Nowlin, Ph.D.

Constructs a directed doctrinal citation network of landmark Sherman Act & Clayton Act Section 7
precedents, computes PageRank and HITS (Authority/Hub) doctrinal centrality, and optionally enriches
recent digital competition rulings from the CourtListener REST API v4 search endpoint.
"""

import os
from pathlib import Path
import networkx as nx
import numpy as np
import pandas as pd
import requests

COURTLISTENER_SEARCH_URL = "https://www.courtlistener.com/api/rest/v4/search/"


def load_landmark_antitrust_corpus() -> tuple[pd.DataFrame, list[tuple[str, str]]]:
    """Curated core of U.S. federal antitrust & Section 7 merger precedents with appellate disposition metadata."""
    cases = [
        ("US_v_Addyston_Pipe_1899", "Addyston Pipe & Steel Co. v. United States", 1899, "SCOTUS", "Sherman_Sec1", 11, "Gov_Win"),
        ("Standard_Oil_1911", "Standard Oil Co. of NJ v. United States", 1911, "SCOTUS", "Sherman_Sec2", 18, "Gov_Win"),
        ("Alcoa_1945", "United States v. Aluminum Co. of America", 1945, "CA2", "Sherman_Sec2", 26, "Gov_Win"),
        ("Brown_Shoe_1962", "Brown Shoe Co. v. United States", 1962, "SCOTUS", "Clayton_Sec7", 19, "Gov_Win"),
        ("Phila_Natl_Bank_1963", "United States v. Philadelphia National Bank", 1963, "SCOTUS", "Clayton_Sec7", 14, "Gov_Win"),
        ("General_Dynamics_1974", "United States v. General Dynamics Corp.", 1974, "SCOTUS", "Clayton_Sec7", 16, "Def_Win"),
        ("BMI_1979", "Broadcast Music, Inc. v. CBS", 1979, "SCOTUS", "Sherman_Sec1", 15, "Def_Win"),
        ("Matsushita_1986", "Matsushita Elec. Indus. Co. v. Zenith Radio", 1986, "SCOTUS", "Sherman_Sec1", 21, "Def_Win"),
        ("Baker_Hughes_1990", "United States v. Baker Hughes Inc.", 1990, "CADC", "Clayton_Sec7", 9, "Def_Win"),
        ("Brooke_Group_1993", "Brooke Group Ltd. v. Brown & Williamson", 1993, "SCOTUS", "Sherman_Sec2", 17, "Def_Win"),
        ("Heinz_2001", "FTC v. H.J. Heinz Co.", 2001, "CADC", "Clayton_Sec7", 7, "Gov_Win"),
        ("Microsoft_2001", "United States v. Microsoft Corp.", 2001, "CADC", "Sherman_Sec2", 13, "Mixed"),
        ("Trinko_2004", "Verizon Communications Inc. v. Law Offices of Curtis V. Trinko", 2004, "SCOTUS", "Sherman_Sec2", 14, "Def_Win"),
        ("Leegin_2007", "Leegin Creative Leather Products v. PSKS", 2007, "SCOTUS", "Sherman_Sec1", 13, "Def_Win"),
        ("Whole_Foods_2008", "FTC v. Whole Foods Market, Inc.", 2008, "CADC", "Clayton_Sec7", 11, "Gov_Win"),
        ("Actavis_2013", "FTC v. Actavis, Inc.", 2013, "SCOTUS", "Sherman_Sec1", 15, "Gov_Win"),
        ("Saint_Alphonsus_2015", "Saint Alphonsus Medical Center v. St. Luke's", 2015, "CA9", "Clayton_Sec7", 12, "Gov_Win"),
        ("Penn_State_Hershey_2016", "FTC v. Penn State Hershey Medical Center", 2016, "CA3", "Clayton_Sec7", 8, "Gov_Win"),
        ("Anthem_Cigna_2017", "United States v. Anthem, Inc.", 2017, "CADC", "Clayton_Sec7", 5, "Gov_Win"),
        ("Ohio_v_Amex_2018", "Ohio v. American Express Co.", 2018, "SCOTUS", "Sherman_Sec1", 16, "Def_Win"),
        ("ATT_TimeWarner_2019", "United States v. AT&T, Inc.", 2019, "CADC", "Clayton_Sec7", 8, "Def_Win"),
        ("NCAA_Alston_2021", "NCAA v. Alston", 2021, "SCOTUS", "Sherman_Sec1", 11, "Gov_Win"),
        ("Illumina_Grail_2023", "Illumina, Inc. v. FTC", 2023, "CA5", "Clayton_Sec7", 11, "Mixed"),
    ]
    nodes_df = pd.DataFrame(
        cases, columns=["case_id", "case_name", "year", "court", "doctrine", "appellate_months", "outcome"]
    )

    # Directed edges: (citing_case -> cited_precedent)
    edges = [
        ("Standard_Oil_1911", "US_v_Addyston_Pipe_1899"),
        ("Alcoa_1945", "Standard_Oil_1911"),
        ("Brown_Shoe_1962", "Standard_Oil_1911"),
        ("Phila_Natl_Bank_1963", "Brown_Shoe_1962"),
        ("General_Dynamics_1974", "Brown_Shoe_1962"),
        ("General_Dynamics_1974", "Phila_Natl_Bank_1963"),
        ("BMI_1979", "Standard_Oil_1911"),
        ("Matsushita_1986", "Standard_Oil_1911"),
        ("Baker_Hughes_1990", "Phila_Natl_Bank_1963"),
        ("Baker_Hughes_1990", "General_Dynamics_1974"),
        ("Brooke_Group_1993", "Matsushita_1986"),
        ("Brooke_Group_1993", "Brown_Shoe_1962"),
        ("Heinz_2001", "Phila_Natl_Bank_1963"),
        ("Heinz_2001", "Baker_Hughes_1990"),
        ("Heinz_2001", "Brown_Shoe_1962"),
        ("Microsoft_2001", "Standard_Oil_1911"),
        ("Microsoft_2001", "Alcoa_1945"),
        ("Microsoft_2001", "Brooke_Group_1993"),
        ("Trinko_2004", "Alcoa_1945"),
        ("Trinko_2004", "Microsoft_2001"),
        ("Leegin_2007", "Standard_Oil_1911"),
        ("Leegin_2007", "BMI_1979"),
        ("Whole_Foods_2008", "Heinz_2001"),
        ("Whole_Foods_2008", "Baker_Hughes_1990"),
        ("Whole_Foods_2008", "Brown_Shoe_1962"),
        ("Actavis_2013", "Standard_Oil_1911"),
        ("Saint_Alphonsus_2015", "Phila_Natl_Bank_1963"),
        ("Saint_Alphonsus_2015", "Baker_Hughes_1990"),
        ("Saint_Alphonsus_2015", "Heinz_2001"),
        ("Penn_State_Hershey_2016", "Brown_Shoe_1962"),
        ("Penn_State_Hershey_2016", "Phila_Natl_Bank_1963"),
        ("Penn_State_Hershey_2016", "Heinz_2001"),
        ("Anthem_Cigna_2017", "Phila_Natl_Bank_1963"),
        ("Anthem_Cigna_2017", "Baker_Hughes_1990"),
        ("Anthem_Cigna_2017", "Heinz_2001"),
        ("Anthem_Cigna_2017", "Saint_Alphonsus_2015"),
        ("Ohio_v_Amex_2018", "Standard_Oil_1911"),
        ("Ohio_v_Amex_2018", "Leegin_2007"),
        ("Ohio_v_Amex_2018", "Brooke_Group_1993"),
        ("ATT_TimeWarner_2019", "Baker_Hughes_1990"),
        ("ATT_TimeWarner_2019", "Brown_Shoe_1962"),
        ("ATT_TimeWarner_2019", "Anthem_Cigna_2017"),
        ("NCAA_Alston_2021", "BMI_1979"),
        ("NCAA_Alston_2021", "Ohio_v_Amex_2018"),
        ("NCAA_Alston_2021", "Actavis_2013"),
        ("Illumina_Grail_2023", "Brown_Shoe_1962"),
        ("Illumina_Grail_2023", "Baker_Hughes_1990"),
        ("Illumina_Grail_2023", "ATT_TimeWarner_2019"),
        ("Illumina_Grail_2023", "Ohio_v_Amex_2018"),
    ]
    return nodes_df, edges


def fetch_live_courtlistener_sample(query: str = '"Clayton Act" "Herfindahl"') -> pd.DataFrame:
    """Queries CourtListener REST API v4 search endpoint (uses optional COURTLISTENER_API_TOKEN if set)."""
    headers = {"User-Agent": "KarsynNowlinAntitrustCorpus/1.0"}
    token = os.getenv("COURTLISTENER_API_TOKEN")
    if token:
        headers["Authorization"] = f"Token {token}"
    try:
        resp = requests.get(
            COURTLISTENER_SEARCH_URL,
            params={"q": query, "type": "o"},
            headers=headers,
            timeout=12,
        )
        if resp.status_code == 200:
            results = resp.json().get("results", [])[:8]
            rows = [
                {
                    "caseName": r.get("caseName"),
                    "court": r.get("court"),
                    "dateFiled": r.get("dateFiled"),
                    "citeCount": r.get("citeCount", 0),
                }
                for r in results
            ]
            return pd.DataFrame(rows)
    except requests.RequestException:
        pass
    return pd.DataFrame()


def analyze_citation_network(nodes_df: pd.DataFrame, edges: list[tuple[str, str]]) -> pd.DataFrame:
    g = nx.DiGraph()
    for _, row in nodes_df.iterrows():
        g.add_node(row["case_id"], **row.to_dict())
    g.add_edges_from(edges)

    pagerank = nx.pagerank(g, alpha=0.85)
    hubs, authorities = nx.hits(g, max_iter=500, normalized=True)
    in_deg = dict(g.in_degree())

    out = nodes_df.copy()
    out["in_citations"] = out["case_id"].map(in_deg)
    out["doctrinal_pagerank"] = out["case_id"].map(pagerank).round(5)
    out["hits_authority_score"] = out["case_id"].map(authorities).round(5)
    out["hits_hub_synthesis_score"] = out["case_id"].map(hubs).round(5)
    return out.sort_values("doctrinal_pagerank", ascending=False)


def main():
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    nodes_df, edges = load_landmark_antitrust_corpus()
    metrics_df = analyze_citation_network(nodes_df, edges)
    metrics_df.to_csv(out_dir / "antitrust_precedent_centrality.csv", index=False)

    sec7 = metrics_df[metrics_df["doctrine"] == "Clayton_Sec7"]
    median_months = float(np.median(sec7["appellate_months"]))

    live_hits = fetch_live_courtlistener_sample()
    if not live_hits.empty:
        live_hits.to_csv(out_dir / "courtlistener_v4_live_sample.csv", index=False)

    print("=== Top Doctrinal Authorities in Federal Antitrust Jurisprudence (PageRank & HITS) ===")
    print(metrics_df[["case_name", "year", "court", "in_citations", "doctrinal_pagerank", "hits_authority_score"]].head(8))
    print(f"\nClayton Act Section 7 Median Appellate Resolution Timeline: {median_months:.1f} months")
    if not live_hits.empty:
        print(f"Live CourtListener REST API v4 opinions retrieved: {len(live_hits)}")


if __name__ == "__main__":
    main()
