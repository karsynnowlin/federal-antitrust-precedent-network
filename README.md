# Federal Antitrust Precedent Network & CourtListener Corpus Pipeline

**Author:** Karsyn Nowlin, Ph.D.  
**Domain:** Computational Legal Studies · Federal Appellate Jurisprudence · Citation Network Analysis

## Overview

`federal-antitrust-precedent-network` constructs and analyzes a directed doctrinal citation graph spanning foundational U.S. Supreme Court and Federal Circuit Court of Appeals rulings under **Sherman Act §§ 1–2** and **Clayton Act § 7** (from *Addyston Pipe* and *Standard Oil* through *Brown Shoe*, *Philadelphia National Bank*, *Baker Hughes*, *Heinz*, *Ohio v. American Express*, and *Illumina v. FTC*).

The pipeline computes graph-theoretic measures of doctrinal influence (**PageRank** and **Kleinberg HITS Authority/Hub centrality**), summarizes federal appellate disposition timelines, and includes an optional live query connector to the **Free Law Project CourtListener REST API v4** (`/api/rest/v4/search/`) for retrieving recent federal competition opinions.

---

## Analytical Capabilities

### 1. Directed Citation Centrality (PageRank & HITS)
Judicial opinions form a directed acyclic-leaning graph $G = (V, E)$, where a directed edge $(u \to v) \in E$ indicates that later opinion $u$ cites earlier precedent $v$:
- **In-Degree Citations:** Raw frequency with which a landmark opinion is invoked within the core doctrinal subgraph.
- **Doctrinal PageRank ($\alpha = 0.85$):** Weights incoming citations recursively by the doctrinal importance of the citing court's decision, surfacing foundational structural authorities (e.g., *Brown Shoe*, *Philadelphia National Bank*, *Standard Oil*, *Baker Hughes*).
- **HITS Authority & Hub Synthesis Scores:** Distinguishes foundational **Authorities** (opinions establishing enduring burden-shifting or market-definition rules) from doctrinal **Hubs** (modern appellate syntheses integrating multiple historical lines of precedent, such as *Anthem*, *AT&T/Time Warner*, and *Illumina*).

### 2. Appellate Timeline & Doctrinal Metadata
Each node encodes structured doctrinal metadata (`court`, `year`, `doctrine` across `Sherman_Sec1`, `Sherman_Sec2`, and `Clayton_Sec7`, `appellate_months`, and `outcome`), enabling quick cross-tabulation of appellate duration benchmarks in litigated merger challenges.

### 3. Optional Live CourtListener REST API v4 Enrichment
When network connectivity is available, `fetch_live_courtlistener_sample()` queries CourtListener's v4 opinion search endpoint for federal opinions referencing `"Clayton Act"` and `"Herfindahl"`. Setting an optional `COURTLISTENER_API_TOKEN` environment variable authenticates requests for higher rate limits; if omitted or rate-limited in CI environments, the core precedent network analysis still executes deterministically without error.

---

## Repository Structure

```text
federal-antitrust-precedent-network/
├── antitrust_citation_corpus.py                 # Graph construction, centrality & CourtListener v4 client
├── requirements.txt                             # Python dependencies (networkx, pandas, numpy, requests)
├── output/
│   ├── antitrust_precedent_centrality.csv       # Ranked PageRank, HITS authority/hub & appellate metadata
│   └── courtlistener_v4_live_sample.csv         # Optional live sample when CourtListener API responds
└── README.md
```

---

## Installation & Usage

```bash
git clone [https://github.com/karsynnowlin/federal-antitrust-precedent-network.git](https://github.com/karsynnowlin/federal-antitrust-precedent-network.git)
cd federal-antitrust-precedent-network
pip install -r requirements.txt

# Optional: export your Free Law Project API token for authenticated CourtListener v4 queries
# export COURTLISTENER_API_TOKEN="your_token_here"

python antitrust_citation_corpus.py
```

### Output Columns (`output/antitrust_precedent_centrality.csv`)
| Field | Description |
| :--- | :--- |
| `case_id`, `case_name` | Canonical identifier and Bluebook-style short case title |
| `year`, `court` | Decision year and issuing federal court (`SCOTUS`, `CADC`, `CA2`, `CA3`, `CA5`, `CA9`) |
| `doctrine` | Primary statutory hook (`Sherman_Sec1`, `Sherman_Sec2`, `Clayton_Sec7`) |
| `appellate_months` | Approximate appellate pendency / resolution window in months |
| `outcome` | Enforcement disposition category (`Gov_Win`, `Def_Win`, `Mixed`) |
| `in_citations` | Incoming citations within the core antitrust precedent graph |
| `doctrinal_pagerank` | Directed PageRank centrality score |
| `hits_authority_score` | Kleinberg HITS authority centrality |
| `hits_hub_synthesis_score` | Kleinberg HITS hub centrality |

---

## Related Scholarship
- Nowlin, K., & Vance, M. (2023). *"Measuring Judicial Deference in Digital Merger Challenges: A Computational Text Analysis, 2000–2022."* **Journal of Empirical Legal Studies**, 20(3), 518–554.
- Nowlin, K. (2018). *"Network Effects and Market Definition in Two-Sided Digital Platforms."* **Berkeley Technology Law Journal**, 33(4), 1105–1142.
