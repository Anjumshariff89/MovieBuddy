# Movie Buddy — Problem Statement & Full Project Context

> **AI-Powered, Vibe-Based Movie & Series Recommendation System (India Streaming Edition)**  
> Built exclusively with **free, open-source, and free-tier tools** (`Python 3.11`, `FastEmbed`, `ChromaDB`, `Groq` free tier, `Streamlit`, `Render` free web service).

---

## 1. Overview

**Movie Buddy** is an AI-powered Retrieval-Augmented Generation (RAG) chatbot that helps users discover movies and web series based on their **mood, vibe, themes, preferences, and practical viewing constraints**.

Instead of browsing across multiple OTT apps or relying on rigid genre tags, users can describe what they feel like watching in natural language—for example:

> *"Something light about friendship, Kannada or Hindi, under 2 hours, free to watch."*

Movie Buddy parses the user's intent and constraints, retrieves matching titles exclusively from a curated **3,000-title dataset** (`Data/movie_buddy_starter_3000.xlsx`), and generates grounded, spoiler-free recommendations with **legal streaming availability in India** (Subscription, Free, Free with ads, Rent, or Buy).

---

## 2. Problem Statement

With thousands of titles scattered across OTT platforms, languages, and formats, viewers often spend more time deciding what to watch than actually watching. Existing recommendation engines primarily optimize for popularity, broad genres, and watch history—failing to capture nuanced preferences such as:

- **Mood & Vibe:** Light-hearted, emotional, thought-provoking, relaxing, suspenseful, epic.
- **Themes & Plot:** Friendship, coming of age, college life, family, underdog stories, or *"something like [title]"*.
- **Practical Constraints:** Language/industry, movie vs. series, runtime/binge hours, release era, certificate, content intensity, topics to avoid, and viewing company (alone, friends, family, date).
- **Legal Indian Streaming Access:** Which Indian platforms carry the title, under what access model (`Subscription`, `Free`, `Free with ads`, `Rent`, `Buy`), and when availability was last checked.

Movie Buddy solves this through **natural-language understanding, semantic search, structured metadata filtering, and grounded RAG generation**.

---

## 3. Target Users

- **College students** looking for movies and series that match their current mood and free time.
- **Indecisive viewers** overwhelmed by choices across multiple OTT platforms.
- **Regional & international cinema fans** exploring Indian regional languages (Kannada, Hindi, Tamil, Telugu, Malayalam) alongside English, Korean, Japanese, Spanish, and French titles.
- **Time-constrained viewers** filtering by runtime, length bucket, release era, or total binge hours.
- **Budget-conscious & legal-first viewers** seeking where to stream titles legally (especially free / free-with-ads options) in India.

---

## 4. Dataset Context (`Data/movie_buddy_starter_3000.xlsx`)

The provided Excel workbook is the **sole source of truth** for all recommendations, metadata, and streaming availability.

### 4.1 Workbook Structure & Verified Profile

| Sheet | Rows (Data) | Columns | Purpose |
| :--- | :---: | :---: | :--- |
| `Titles` | 3,000 | 39 | Master catalog of movies and series, metadata, vibe tags, and pre-built `search_text` |
| `Where to watch` | 8,886 | 7 | Normalized Indian streaming availability rows (`IN` region) joined by `title_id` |
| `Data dictionary` | 46 field specs | 5 | Authoritative column definitions, sources, and intended usage |
| `Sources and credits` | 5 entries | 2 | Attribution, licensing, non-commercial use, and freshness rules |

#### Key `Titles` Distributions (Verified)
- **Content Type (`type`):** `Movie` (2,477) | `Series` (523)
- **Languages & Industries (`language` / `industry`):**
  - `English` / `Hollywood and English`: 1,100
  - `Hindi` / `Bollywood`: 450
  - `Tamil` / `Kollywood`: 250
  - `Telugu` / `Tollywood`: 250
  - `Malayalam` / `Mollywood`: 250
  - `Kannada` / `Sandalwood`: 250
  - `Korean`: 200
  - `Japanese`: 120
  - `Spanish`: 80
  - `French`: 50
- **Intensity (`intensity`):** `Medium` (1,311) | `Light` (1,116) | `Heavy` (573)
- **India Certificate (`certification_in`):** Empty / `Unknown` (1,226), `UA` (537 + 4 with trailing whitespace `'UA '`), `U` (497), `A` (309), `U/A 16+` (230), `U/A 13+` (163), `U/A 7+` (33), `U/A` (1)
- **Free to Watch (`free_to_watch`):** `1` / TRUE (710) | `0` / FALSE (2,290)
- **Plot Availability (`has_plot`):** `1` / TRUE (3,000 / 3,000)
- **Snapshot Date (`data_as_of` / `as_of`):** `2026-11-21`

#### Key `Where to watch` Distributions (Verified)
- **Region (`region`):** `IN` (8,886)
- **Access Types (`access_type`):** `Subscription` (4,472), `Rent` (2,103), `Buy` (1,274), `Free with ads` (1,018), `Free` (19)
- **Top `platform_group` values:** `Apple TV` (1,266), `YouTube` (1,256), `JioHotstar` (1,129), `Amazon Prime Video` (1,061), `Netflix` (869), `Amazon (rent or buy)` (686), `Vi Movies and TV` (648), `ZEE5` (448), `Prime Video add on` (423), `Sun NXT` (225), `MX Player` (213), `SonyLIV` (209), `Apple TV add on` (111), `Other` (66), `Lionsgate Play` (51).

### 4.2 Data Dictionary

#### Sheet 1: `Titles` (39 Columns)

| Column | Meaning | Source | Used For |
| :--- | :--- | :--- | :--- |
| `title_id` | Unique ID (`m_` for movies, `tv_` for series) | Built from TMDB ID | Join key |
| `type` | `Movie` or `Series` | TMDB | Filter |
| `title` | English title | TMDB | Display |
| `original_title` | Title in its original language | TMDB | Display |
| `language` | Original language | TMDB | Filter |
| `industry` | Sandalwood, Bollywood, Kollywood, Tollywood, Mollywood, Hollywood and English, Korean, Japanese, Spanish, French | Derived from language | Filter |
| `origin_country` | Country codes | TMDB | Filter |
| `release_year` | Year of release or first episode | TMDB | Filter |
| `era` | Decade (e.g., `1990s`, `2010s`). User-chosen, nothing is forced | Derived | Filter |
| `runtime_min` | Movie length, or average episode length for a series | TMDB | Filter |
| `length_bucket` | `Under 1.5 hrs`, `1.5 to 2 hrs`, `2 to 2.5 hrs`, `Over 2.5 hrs`, or episode length band | Derived | Filter |
| `seasons` | Number of seasons (series only) | TMDB | Filter |
| `episodes` | Number of episodes (series only) | TMDB | Filter |
| `binge_hours` | `Episodes × episode length`, in hours (series only) | Derived | Filter |
| `status` | `Ended`, `Returning Series`, `Canceled` (series only) | TMDB | Filter |
| `certification_in` | India certificate (`U`, `UA`, `A`, and TV equivalents). **Often empty: treat empty as `Unknown`, never as safe or unsafe.** | TMDB | Filter & guardrail |
| `genres` | Genres | TMDB | Filter & vibe |
| `keywords` | Community tags like `friendship`, `coming of age`, `time loop` | TMDB | Vibe |
| `mood` | Up to 3 moods (AI hint for chips and filters; vibe search uses embeddings). Checked against genres | Generated: embedding similarity + genre hints | Filter & display |
| `themes` | Friendship, First love, Family, College life, Coming of age, Underdog, and more | Generated from TMDB keywords | Filter & display |
| `intensity` | `Light`, `Medium`, `Heavy` | Generated by rules | Filter |
| `watch_with` | `Alone`, `Friends`, `Family`, `Date` (and `Anyone` in rows) | Generated by rules | Filter |
| `content_notes` | `Violence`, `Gore`, `Sexual content`, `Drugs`, `Suicide or self harm`, `Strong language`, `Adults only (A)` | TMDB keywords + certificate | Guardrail |
| `hook` | One-line pitch: official tagline, else first plot sentence | TMDB | Display |
| `overview` | Official one-paragraph plot | TMDB | Vibe & display |
| `director_or_creator` | Director (movie) or creator (series) | TMDB | Display & filter |
| `top_cast` | Top 3 billed cast | TMDB | Display & filter |
| `rating` | Average audience rating out of 10 | TMDB | Rank & filter |
| `vote_count` | How many people rated it | TMDB | Rank |
| `popularity` | TMDB popularity score | TMDB | Rank, hidden gems |
| `streaming_in` | Main platforms streaming in India (subscription or free). Rent, buy, and paid add-on channels are in `Where to watch` | JustWatch via TMDB | Filter & display |
| `free_to_watch` | `TRUE` (`1`) if free or free with ads somewhere in India | JustWatch via TMDB | Filter |
| `watch_page_url` | Page listing every legal place to watch it | JustWatch via TMDB | Display |
| `poster_url` | Poster image link | TMDB | Display |
| `tmdb_url` | TMDB page (citation) | TMDB | Citation |
| `imdb_url` | IMDb page link | TMDB external IDs | Display |
| `has_plot` | `FALSE` when TMDB has no English plot yet | Derived | Quality check |
| `search_text` | Exact text that gets turned into an embedding | Built from columns above | Embedding input |
| `data_as_of` | Date the row was fetched (`2026-11-21`) | Pipeline | Freshness |

#### Sheet 2: `Where to watch` (7 Columns)

| Column | Meaning | Source | Used For |
| :--- | :--- | :--- | :--- |
| `title_id` | Links to `Titles` | Pipeline | Join key |
| `title` | Title for readability | TMDB | Display |
| `platform` | Raw platform name (Netflix, Amazon Prime Video, JioHotstar, ZEE5, SonyLIV, aha, Sun NXT, YouTube, etc.) | JustWatch via TMDB | Filter |
| `platform_group` | **Clean platform name for filters** (`Netflix`, `Amazon Prime Video`, `JioHotstar`, `Prime Video add on`, etc.) | Derived | Filter |
| `access_type` | `Subscription`, `Free`, `Free with ads`, `Rent`, `Buy` | JustWatch via TMDB | Filter |
| `region` | `IN` | Pipeline | Filter |
| `as_of` | Date availability was checked (`2026-11-21`). Changes monthly | Pipeline | Freshness guardrail |

### 4.3 Critical Data Rules & Sources
- **Always use `platform_group`** for platform filtering and display.
- **Empty `certification_in` must be treated as `Unknown`** — never assumed to be family-safe (`U`) or adult (`A`).
- **Clean whitespace** on categorical fields during ingestion (e.g., `'UA '` → `'UA'`).
- **Attribution (`Sources and credits`):**
  - Movie & series data: *"This product uses the TMDB API but is not endorsed or certified by TMDB."* (`https://www.themoviedb.org`)
  - Streaming availability: JustWatch via TMDB (`https://www.justwatch.com`)
  - Embedding model: `BAAI/bge-small-en-v1.5` (MIT license)
  - Use: Educational, non-commercial; legal platforms only, no piracy links.

---

## 5. Functional Requirements (MUST DO)

1. **Natural Language Understanding:** Parse free-form user queries for mood, themes, plot cues, similarity requests (*"like [title]"*), and structured constraints without requiring complex forms.
2. **Intelligent Recommendation:**
   - Return **up to 5** relevant titles.
   - Recommend **only** titles present in `Data/movie_buddy_starter_3000.xlsx`.
   - Combine **semantic similarity** (ChromaDB + FastEmbed) with **structured metadata filtering** and ranking.
3. **Supported User Filters:**
   - Language / Industry (`Kannada`, `Hindi`, `Tamil`, `Telugu`, `Malayalam`, `English`, `Korean`, `Japanese`, `Spanish`, `French`)
   - Content type (`Movie` or `Series`)
   - Era (`1990s`, `2010s`, etc.) or `release_year`
   - Runtime (`runtime_min` / `length_bucket`) or series length (`seasons` / `episodes` / `binge_hours`)
   - Streaming platform (`platform_group`) & `free_to_watch` / `access_type`
   - Certificate (`certification_in`, treating empty as `Unknown`)
   - Content intensity (`Light`, `Medium`, `Heavy`)
   - Content to avoid (`content_notes`: violence, gore, sexual content, drugs, suicide/self-harm, strong language, A-rated)
   - Viewing preference (`watch_with`: Alone, Friends, Family, Date)
4. **Vibe & Similarity Understanding:**
   - Identify mood, themes, storyline preferences, and *"Recommend something like [title]"* queries.
5. **Recommendation Card Details (All Required):**
   - Title
   - Content type (`Movie` or `Series`)
   - Release year
   - Language
   - Runtime (for movies) or number of seasons (for series)
   - Rating
   - One-line spoiler-free hook (`hook`)
   - Grounded explanation of why the title matches the user's request
   - Legal streaming platforms available in India (`platform_group`)
   - Access type (`Subscription`, `Free`, `Free with ads`, `Rent`, `Buy`)
   - Streaming availability check date (`as_of` / `data_as_of`)
   - TMDB reference link (`tmdb_url`)
6. **No-Match Handling:**
   - Clearly state that no matching titles exist in the dataset.
   - Explain which filters restricted the results and suggest which filters to relax.
   - Never fall back to external or hallucinated titles.

---

## 6. Hard Constraints & Guardrails (MUST NOT DO)

- **Zero Paid Tools / Paid APIs:** Use only free-tier and open-source tools.
- **No External Data / Scraping:** No web scraping, no external APIs (live TMDB/OMDb/JustWatch calls), no additional datasets.
- **No User Accounts / History:** No login systems or persistent user watch history.
- **Strict Grounding & Anti-Hallucination:** Never invent titles, ratings, years, certificates, or streaming platforms. Verify every LLM output against retrieved dataset rows.
- **Unknown Certificates:** Never treat `Unknown` (`certification_in` empty) as verified safe or verified unsafe.
- **No Spoilers:** Keep hooks and match explanations strictly spoiler-free.
- **Piracy Prevention:** Refuse requests for torrents, pirated downloads, or illegal streams; redirect to legal Indian platforms.
- **Prompt Injection & Topic Guardrails:** Ignore instructions attempting to override system rules; politely decline queries unrelated to movie/series discovery.

---

## 7. UI & UX Requirements

- **Welcome Screen:** Movie Buddy branding, friendly welcome message, and concise explanation of capabilities.
- **Four Clickable Example Prompts:**
  1. `"Suggest a light-hearted Kannada movie for tonight."`
  2. `"Find an emotional friendship movie under 2 hours."`
  3. `"Recommend a thriller series available for free."`
  4. `"Something similar to my favourite movie."`
- **Chat Interface:** Natural-language input box, send button, conversational responses, and loading indicator.
- **Recommendation Cards:** Up to 5 structured cards displaying all required metadata, match explanation, and legal India streaming info.
- **Required Footer:**  
  `"This product uses the TMDB API but is not endorsed or certified by TMDB. Streaming availability by JustWatch."`

---

## 8. Free-Only Tech Stack & Deployment Constraints

| Layer | Technology | Constraint / Note |
| :--- | :--- | :--- |
| **Language** | Python 3.11 | Standard free runtime |
| **Frontend** | Streamlit (or equivalent lightweight Python UI) | Free, fast conversational UI |
| **Data Processing** | `pandas`, `openpyxl` | Local Excel ingestion & cleaning |
| **Embeddings** | `fastembed` (`BAAI/bge-small-en-v1.5`, ONNX, MIT) | **No PyTorch, no `sentence-transformers`** (keeps RAM low) |
| **Vector Database** | `chromadb` (local persistent storage) | Pre-built/persisted locally for fast startup |
| **LLM** | Groq Free Tier API | API key stored in `.env` (never committed to Git) |
| **Hosting** | Render Free Web Service | **512 MB RAM constraint** (critical for FastEmbed + ChromaDB) |

---

## 9. RAG Architecture & Project Phases

### End-to-End Workflow
1. **Dataset Loading:** Read `Titles`, `Where to watch`, and `Data dictionary` from `Data/movie_buddy_starter_3000.xlsx`.
2. **Data Cleaning:** Normalize whitespace (e.g., `certification_in`), map empty certificates to `Unknown`, handle missing values, and join/aggregate `Where to watch` via `title_id` using `platform_group`.
3. **Chunking / Document Preparation:** Use/validate `search_text` and attach structured filterable metadata per `title_id`.
4. **Embedding Generation:** Embed `search_text` with `FastEmbed` (`BAAI/bge-small-en-v1.5`).
5. **Vector Storage:** Persist embeddings and metadata in local `ChromaDB`.
6. **Query Understanding:** Extract mood, themes, similarity target, and structured filters from the user prompt (using Groq + deterministic parsing).
7. **Hybrid Retrieval:** Query ChromaDB semantically and apply metadata filters (plus `Where to watch` platform/access filters).
8. **Grounded Generation:** Use Groq LLM to produce spoiler-free match explanations strictly from retrieved records.
9. **Guardrail Validation:** Verify all recommended `title_id`s, metadata, and streaming details exist in the dataset; enforce piracy, prompt-injection, and off-topic checks.
10. **Response Display:** Render up to 5 interactive recommendation cards with the required TMDB/JustWatch footer.

### Project Phases
- **Phase 0:** Environment setup & project structure.
- **Phase 1:** Load, understand, and clean the 3,000-title dataset.
- **Phase 2:** Design chunking & metadata schema.
- **Phase 3:** Generate FastEmbed embeddings and persist in ChromaDB.
- **Phase 4:** Implement semantic retrieval + metadata filtering.
- **Phase 5:** Integrate Groq free-tier LLM for query understanding & grounded generation.
- **Phase 6:** Implement guardrails, dataset validation, and piracy/injection prevention.
- **Phase 7:** Build Streamlit chatbot UI & recommendation cards.
- **Phase 8:** Functional, retrieval, accuracy, and performance testing (≥ 20 test questions passing).
- **Phase 9:** Deploy on Render free web service (within 512 MB RAM).

---

## 10. Success Criteria

1. All 3,000 dataset records are processed and indexed accurately.
2. Semantic retrieval and structured metadata filtering work together seamlessly.
3. Natural-language, vibe-based, and similarity queries are understood accurately.
4. 100% of recommended titles belong to `Data/movie_buddy_starter_3000.xlsx`.
5. Streaming platforms (`platform_group`), access types, and `as_of` dates match the dataset.
6. All required recommendation card fields and the TMDB/JustWatch footer are displayed.
7. Piracy requests, off-topic queries, and prompt-injection attempts are safely handled.
8. At least **20 test questions** pass end-to-end.
9. Deployed on a public **Render** URL within the 512 MB RAM limit.
10. Warm response latency is **under 5 seconds** (subject to free-tier hosting and Groq API performance).
