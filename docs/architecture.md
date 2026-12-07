# Movie Buddy — System Architecture

> **Split into Offline Ingestion & Online Retrieval**  
> Designed around [problemStatement.md](file:///c:/Users/Kulsu/Downloads/RAG%20Workshop/docs/problemStatement.md) using **100% free tools** (`Python 3.11`, `Pandas`, `OpenPyXL`, `FastEmbed` ONNX, `ChromaDB`, `Groq` free tier, `Streamlit`, and `Render` free web service within a **512 MB RAM** budget).

---

## 1. High-Level Architecture Overview

Movie Buddy separates heavy data processing and embedding generation (**Offline Ingestion**) from low-latency user query handling (**Online Retrieval**). This split ensures the Render free-tier web service starts fast, stays well under 512 MB RAM, and responds in under 5 seconds when warm.

```mermaid
flowchart LR
    subgraph OFFLINE["Offline Ingestion (Build / Prep Time)"]
        XLS["Data/movie_buddy_starter_3000.xlsx\nTitles (3,000) and Where to watch (8,886)"]
        CLEAN["Clean and Normalize\nPandas + OpenPyXL"]
        EMB_OFF["FastEmbed ONNX\nBAAI/bge-small-en-v1.5"]
        XLS --> CLEAN --> EMB_OFF
    end

    subgraph STORAGE["Local Persistent Artifacts"]
        CHROMA[("ChromaDB\n3,000 Vectors + Metadata")]
        LOOKUP[("Cleaned Lookup Store\nTitles + Where to watch by title_id")]
    end

    subgraph ONLINE["Online Retrieval (Render 512 MB Runtime)"]
        UI["Streamlit Chat UI\nWelcome + 4 Prompts + Cards"]
        GUARD_IN["Input Guardrails\nTopic, Piracy and Injection"]
        NLU["Query Understanding\nGroq Free Tier"]
        RET["Hybrid Retrieval\nSemantic + Metadata Filter"]
        GEN["Grounded Generation\nGroq Free Tier"]
        GUARD_OUT["Output Validation\nDataset and Spoiler Check"]

        UI --> GUARD_IN --> NLU --> RET --> GEN --> GUARD_OUT --> UI
    end

    EMB_OFF --> CHROMA
    CLEAN --> LOOKUP
    CHROMA --> RET
    LOOKUP --> RET
    LOOKUP --> GUARD_OUT
```

---

## 2. Offline Ingestion Pipeline

Offline ingestion runs once (locally or during the build step) to transform `Data/movie_buddy_starter_3000.xlsx` into a clean, query-ready vector store and normalized lookup index.

```mermaid
flowchart TD
    A["Load Excel Workbook\nData/movie_buddy_starter_3000.xlsx"] --> B["Read Sheets\nTitles (3,000 rows, 39 cols)\nWhere to watch (8,886 rows, 7 cols)\nData dictionary and Sources"]
    B --> C["Clean Titles Sheet\nStrip whitespace (e.g. 'UA ' to 'UA')\nEmpty certification_in to 'Unknown'\nNormalize booleans (free_to_watch, has_plot)"]
    B --> D["Clean Where to watch Sheet\nFilter region = 'IN'\nUse platform_group (not raw platform)\nPreserve access_type and as_of (2026-11-21)"]
    C --> E["Join and Aggregate by title_id\nAttach Indian platform_group list,\naccess_types, and as_of date"]
    D --> E
    E --> F["Prepare Documents and Metadata\nDocument = search_text (3,000 with plot)\nMetadata = filterable fields and IDs"]
    F --> G["Generate Embeddings\nFastEmbed (BAAI/bge-small-en-v1.5, ONNX)\nNo PyTorch / No sentence-transformers"]
    G --> H["Persist Vector Store\nChromaDB Local Persistent Storage"]
    E --> I["Persist Normalized Lookup\nFast title_id to full card and streaming rows"]
```

### Key Offline Design Decisions
- **Sole Source of Truth:** Only `Data/movie_buddy_starter_3000.xlsx` is ingested; no external TMDB/JustWatch API calls or scraping.
- **Certificate Safety:** All 1,226 rows with empty `certification_in` are explicitly stored as `"Unknown"` so downstream filters never treat them as family-safe (`U`) or adult (`A`).
- **Platform Normalization:** Filtering and display always use `platform_group` (e.g., `Netflix`, `Amazon Prime Video`, `JioHotstar`, `Prime Video add on`, `YouTube`, `Apple TV`) joined via `title_id`.
- **Memory-Efficient Embeddings:** `FastEmbed` (`BAAI/bge-small-en-v1.5`, MIT license) runs on ONNX Runtime without PyTorch, keeping build and runtime memory minimal.
- **Pre-Computed Vectors:** Persisting ChromaDB on disk means the live Render app never re-embeds the 3,000 titles at startup.

---

## 3. Online Retrieval & Generation Pipeline

Online retrieval handles each user message in real time, combining pre-flight safety checks, structured + semantic search, grounded LLM explanation, and post-generation verification.

```mermaid
flowchart TD
    U["User Natural-Language Query\ne.g. 'Light Kannada friendship movie under 2h, free'"] --> G1{"Pre-Flight Guardrails\nMovie/Series topic?\nNo piracy or prompt injection?"}
    G1 -->|"Blocked"| R_BLOCK["Safe Refusal Response\nDecline off-topic / piracy\nRedirect to legal Indian streaming"]
    G1 -->|"Allowed"| NLU["Query Understanding (Groq Free Tier)\nExtract vibe/mood/themes, similarity title,\nand structured filters"]
    NLU --> SIM{"Similarity Query?\ne.g. 'Like Title'"}
    SIM -->|"Yes"| LK_TITLE["Lookup Target Title in Dataset\nUse its search_text / overview for vector query"]
    SIM -->|"No"| EMB_Q["Embed Vibe Query\nFastEmbed (BAAI/bge-small-en-v1.5)"]
    LK_TITLE --> EMB_Q
    EMB_Q --> HYB["Hybrid Retrieval (ChromaDB + Lookup)\n1. Semantic top-K search\n2. Metadata filters (language, type, era,\nruntime, intensity, cert, watch_with, avoid notes)\n3. Where-to-watch filter (platform_group, free)"]
    HYB --> CNT{"Matches Found?"}
    CNT -->|"0 Matches"| NOMATCH["No-Match Handler\nState 0 matches in dataset\nExplain restrictive filters and suggest relaxations"]
    CNT -->|"1 to 5 Matches"| RANK["Rank and Cap Results\nRelevance + rating/popularity tie-break\nSelect top 5 titles"]
    RANK --> LLM["Grounded Generation (Groq Free Tier)\nGenerate spoiler-free 'Why it matches'\nStrictly from retrieved dataset fields"]
    LLM --> G2["Post-Generation Guardrail Check\nVerify title_ids exist in dataset\nVerify year, rating, cert, platforms, as_of, tmdb_url"]
    G2 --> CARDS["Render Streamlit UI\nUp to 5 Recommendation Cards +\nTMDB / JustWatch Attribution Footer"]
```

### Online Request Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant Guard as Guardrails
    participant Groq as Groq LLM (Free Tier)
    participant FE as FastEmbed (ONNX)
    participant DB as ChromaDB and Lookup

    User->>UI: Submit natural-language prompt
    UI->>Guard: Check topic, piracy, prompt injection
    alt Unsafe or off-topic
        Guard-->>UI: Polite refusal / legal-only notice
    else Valid movie/series query
        Guard->>Groq: Parse intent, mood, and structured filters
        Groq-->>Guard: JSON filters and vibe query
        Guard->>FE: Embed vibe query (384-dim vector)
        FE-->>DB: Vector search + metadata and platform_group filters
        alt 0 results
            DB-->>UI: No-match message and filter relaxation tips
        else 1-5 results
            DB->>Groq: Retrieved records (hook, overview, streaming, as_of)
            Groq-->>Guard: Spoiler-free match explanations
            Guard->>Guard: Verify all title_ids and facts against dataset
            Guard-->>UI: Up to 5 Recommendation Cards and Footer
        end
    end
```

---

## 4. Guardrails & Grounding Architecture

Every layer enforces the rules in [problemStatement.md](file:///c:/Users/Kulsu/Downloads/RAG%20Workshop/docs/problemStatement.md):

| Stage | Guardrail | Enforcement Mechanism |
| :--- | :--- | :--- |
| **Input** | Topic Restriction & Piracy Prevention | Reject non-entertainment queries and torrent/piracy requests before retrieval |
| **Input** | Prompt Injection Protection | System prompt isolation + rule-based pattern checks; user text cannot override dataset grounding |
| **Retrieval** | Unknown Certificate Safety | `certification_in == "Unknown"` is excluded when a user requests strictly `U` or family-verified content, never assumed safe |
| **Retrieval** | Content-to-Avoid Filtering | Exclude titles whose `content_notes` match user-avoided categories (e.g., `Violence`, `Gore`, `Drugs`, `Suicide or self harm`) |
| **Generation** | Zero Hallucination & No Spoilers | Groq receives only retrieved `title_id` records and is instructed to write spoiler-free explanations without inventing metadata |
| **Output** | Dataset & Streaming Verification | Deterministic validator checks every `title_id`, `platform_group`, `access_type`, `as_of`, and `tmdb_url` against the local lookup store |

---

## 5. Deployment & 512 MB RAM Budget (Render Free Tier)

| Component | Runtime Footprint Strategy |
| :--- | :--- |
| **Embedding Model** | `FastEmbed` (`BAAI/bge-small-en-v1.5` ONNX) cached once via `@st.cache_resource`; avoids PyTorch (~1+ GB) |
| **Vector Database** | Pre-built local persistent `ChromaDB` loaded in read-only/query mode via `@st.cache_resource` |
| **LLM Inference** | Offloaded to **Groq Free Tier** via HTTPS using `.env` secret (`GROQ_API_KEY`, never committed to Git) |
| **UI & App Server** | Single-process **Streamlit** app on Render Free Web Service; target `< 5s` warm response latency |
