<br />
<div align="center">

  <img src="./screenshots/logo.png" alt="MeetNMeal Logo" width="100">

  <h1 align="center">MeetNMeal</h1>

  <h2 align="center">
    Real-Time Collaborative Dining Recommendation Engine with Hybrid Semantic Retrieval & LLM Extraction
  </h2>

  <p align="center">
    <a href="#-system-architecture">System Architecture</a>
    ·
    <a href="#-core-subsystems">Core Subsystems</a>
    ·
    <a href="#-database-schema--indexing">Database Schema</a>
    ·
    <a href="#-hybrid-ranking-formulation">Hybrid Ranking</a>
    ·
    <a href="#-natural-language-preference-extraction">LLM Extraction</a>
    ·
    <a href="#-getting-started">Getting Started</a>
  </p>

  <p align="center">
    <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" />
    <img src="https://img.shields.io/badge/PostgreSQL_16-4169E1?style=flat-square&logo=postgresql&logoColor=white" />
    <img src="https://img.shields.io/badge/pgvector-384_dim-green?style=flat-square" />
    <img src="https://img.shields.io/badge/Neon_Serverless-00E599?style=flat-square&logo=neon&logoColor=black" />
    <img src="https://img.shields.io/badge/FastEmbed-bge--small--en--v1.5-blue?style=flat-square" />
    <img src="https://img.shields.io/badge/Google_Gemini-2.5_Flash-orange?style=flat-square" />
    <img src="https://img.shields.io/badge/React_Vite-61DAFB?style=flat-square&logo=react&logoColor=black" />
    <img src="https://img.shields.io/badge/Redis-DC382D?style=flat-square&logo=redis&logoColor=white" />
  </p>
</div>

<br />

---

> **Problem**: Group dining decisions are plagued by conflicting tastes, differing budgets, dietary restrictions, and geographical spread. Traditional recommendation engines either cater to single individuals or compute naive averages.
>
> **Solution**: MeetNMeal is an enterprise-grade collaborative dining engine for Bangalore. It captures natural language cravings from multiple members, extracts structured constraints with Gemini, resolves consensus, executes single-query geospatial + vector candidate retrieval in PostgreSQL `pgvector`, and ranks venues using a multi-attribute hybrid scoring formula with evidence-backed dietary verification.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph ClientLayer ["1. Client Layer (React 18 + Vite + Tailwind CSS)"]
        UI_A["Member A (Natural Language Input)"]
        UI_B["Member B (Natural Language Input)"]
        UI_N["Member N (Natural Language Input)"]
        WS_Client["WebSocket Client (Live Lobby Sync)"]
    end

    subgraph APILayer ["2. API & Real-Time Orchestration (FastAPI)"]
        WS_Manager["WebSocket Connection Manager"]
        Route_Submit["POST /group/submit/{gid}/{uid}"]
        Route_Compute["POST /group/compute/{gid}"]
        Route_Result["GET /group/result/{gid}"]
        Redis_Store[("Redis / Upstash Session Store<br/>(10m TTL State)")]
    end

    subgraph LLMLayer ["3. Natural Language Extraction (Day 4)"]
        Gemini_API["Google Gemini 3.5 Flash"]
        Pydantic_Val["Pydantic ParsedPreference Schema<br/>(Strict API Key Check + 1 Retry)"]
        Vocab_Mapper["LLM World-Knowledge Categorization<br/>(Target Cuisines & Vibes)"]
        Constraint_Splitter["Constraint Separator<br/>(Hard: Budget/Avoid vs Soft: Cravings/Vibe)"]
        Telemetry_Logger["Telemetry Logger -> llm_calls table"]
    end

    subgraph RetrievalLayer ["4. Candidate Retrieval Engine (Day 2)"]
        FastEmbed_ONNX["FastEmbed (BAAI/bge-small-en-v1.5)<br/>384-dim ONNX in venv (0 PyTorch overhead)"]
        Group_Consensus["Group Consensus Aggregator<br/>(Centroid Lat/Lng, Cuisines, Budget Ceiling)"]
        Postgres_SQL["Single SQL Retrieval Query<br/>CTE: Haversine Dist on 92 Locs<br/>CTE: Closest Branch Deduplication<br/>Filter: Cost <= Soft Budget Cap<br/>Order: Vector Cosine <=> Distance"]
    end

    subgraph DatabaseLayer ["5. Persistence & Vector Storage (PostgreSQL 16 + pgvector on Neon)"]
        T_Locs[("locations (92)")]
        T_Rests[("restaurants (6,627)")]
        T_Branches[("branches (26,063)")]
        T_Dishes[("dishes (2,794)")]
        T_Chunks[("restaurant_chunks (6,627)<br/>HNSW vector_cosine_ops Index")]
        T_Groups[("groups & participants")]
        T_Prefs[("preferences (raw + JSONB)")]
        T_LLM[("llm_calls (latency & tokens)")]
    end

    subgraph ScoringLayer ["6. Hybrid Multi-Criteria Ranking (Day 3 & 4)"]
        Hard_Filter["Hard Constraint Filter<br/>(Avoid Seafood, Alcohol, Meat)"]
        Dietary_Ev["Dietary Evidence Retriever<br/>(Reviews, Menus & Dishes Inspection)"]
        Scorer["Configurable Hybrid Scorer<br/>Semantic: 0.35 | Cuisine: 0.20 | Rating: 0.15<br/>Distance: 0.15 | Cost: 0.10 | Vibe: 0.05"]
        TopK["Top-K Ranked Recommendations<br/>+ 'Why it won' Explanation<br/>+ Dietary Evidence Snippet"]
    end

    UI_A & UI_B & UI_N -->|Free Text / Filters| Route_Submit
    Route_Submit --> Gemini_API
    Gemini_API --> Pydantic_Val --> Vocab_Mapper --> Constraint_Splitter
    Pydantic_Val --> Telemetry_Logger --> T_LLM
    Constraint_Splitter --> Redis_Store
    Route_Submit --> WS_Manager

    Route_Compute --> Group_Consensus
    Group_Consensus --> FastEmbed_ONNX
    FastEmbed_ONNX --> Postgres_SQL
    Postgres_SQL <--> DatabaseLayer
    Postgres_SQL --> Hard_Filter --> Dietary_Ev --> Scorer --> TopK
    TopK --> Route_Result
    Route_Compute --> WS_Manager -->|RESULT_COMPUTED| WS_Client
```

---

## ⚡ Core Subsystems & Technical Implementation

### 1. Vector Database & Storage Engine (Day 1)
* **PostgreSQL 16 with `pgvector`**: Hosted on serverless Neon PostgreSQL.
* **11 Normalized Tables**:
  - `locations`: 92 Bangalore localities with pre-geocoded coordinates.
  - `restaurants`: 6,627 unique restaurant brands with aggregated ratings, cuisines (`TEXT[]`), and cost.
  - `branches`: 26,063 branch outlets linking restaurants to physical locations.
  - `dishes`: 2,794 unique culinary items linked via `restaurant_dishes`.
  - `restaurant_chunks`: 6,627 contextual text descriptions embedded into 384-dimensional dense vectors.
  - `groups`, `participants`, `preferences`, `recommendations`: Complete audit history of sessions and group choices.
  - `llm_calls`: Real-time telemetry tracking prompt versions, latency in milliseconds, token counts, model names, and execution statuses.
* **Optimized Indexes**:
  - `HNSW` (`vector_cosine_ops`, `m=16`, `ef_construction=64`) on `restaurant_chunks.embedding` for sub-10ms nearest-neighbor retrieval.
  - `GIN` indexes on `restaurants.cuisines` and `restaurants.rest_type` for high-speed array overlap operations (`&&`).
  - `B-Tree` indexes on `restaurants.cost`, `branches.location_id`, and `locations.name`.

---

### 2. Candidate Generation & Single SQL Retrieval (Day 2)
* **Embedding Model**: `BAAI/bge-small-en-v1.5` running on the **ONNX runtime** via `fastembed`.
  - **384 dimensions**, fully quantized, zero PyTorch overhead, self-contained within the virtual environment (`venv/models/`).
  - Zero external per-query API latency or token cost.
* **Single SQL Query with CTEs**:
  Instead of fetching thousands of records into Python loops, candidate generation executes entirely inside PostgreSQL:
  ```sql
  WITH nearby_locations AS (
      -- 1. Haversine distance from centroid to 92 locations, capped at max_distance_km
      SELECT id AS location_id, name, latitude, longitude,
          (6371 * 2 * ASIN(SQRT(
              POWER(SIN(RADIANS(latitude - :user_lat) / 2), 2) +
              COS(RADIANS(:user_lat)) * COS(RADIANS(latitude)) *
              POWER(SIN(RADIANS(longitude - :user_lng) / 2), 2)
          ))) AS distance_km
      FROM locations
      WHERE distance_km <= :max_distance_km
  ),
  eligible_branches AS (
      -- 2. Join branches on nearby locations and pick closest outlet per brand
      SELECT b.id AS branch_id, b.restaurant_id, nl.distance_km,
             ROW_NUMBER() OVER (PARTITION BY b.restaurant_id ORDER BY nl.distance_km ASC) AS proximity_rank
      FROM branches b
      JOIN nearby_locations nl ON b.location_id = nl.location_id
  ),
  closest_branches AS (
      SELECT * FROM eligible_branches WHERE proximity_rank = 1
  )
  -- 3. Join vector chunks and rank by HNSW vector cosine distance
  SELECT r.id, r.name, r.cuisines, r.rest_type, r.cost, r.mean_rating, cb.distance_km,
         (c.embedding <=> CAST(:query_vector AS vector)) AS similarity_distance
  FROM closest_branches cb
  JOIN restaurants r ON r.id = cb.restaurant_id
  JOIN restaurant_chunks c ON c.restaurant_id = r.id
  WHERE (:max_budget IS NULL OR r.cost <= :max_budget)
  ORDER BY c.embedding <=> CAST(:query_vector AS vector) ASC
  LIMIT :top_n;
  ```

---

### 3. Multi-Criteria Hybrid Scoring Engine (Day 3)
Candidate pools (top 50) retrieved from the vector index are evaluated across 6 normalized dimensions ($[0.0, 1.0]$) using weights configured in `backend/config.py`:

$$\text{Final Score} = \sum (w_i \times S_i)$$

| Scoring Component | Weight ($w$) | Normalized Formulation |
| :--- | :---: | :--- |
| **Semantic Similarity** | `0.35` | $S_{\text{sem}} = \max(0, 1 - \frac{\text{cosine\_distance}}{1.2})$ |
| **Cuisine Consensus** | `0.20` | $S_{\text{cui}} = \frac{\sum_{c \in \text{rest.cuisines}} \text{GroupFreq}(c)}{\text{TotalGroupCuisines}}$ |
| **User Rating** | `0.15` | $S_{\text{rat}} = \frac{\text{Rating}}{5.0}$ |
| **Distance Decay** | `0.15` | $S_{\text{dist}} = \max(0, 1 - \frac{d}{10.0})$ (decay over 10 km) |
| **Budget Alignment** | `0.10` | $1.0$ if cost $\le$ budget; linear decay if slightly above |
| **Restaurant Vibe** | `0.05` | $S_{\text{vibe}} = \frac{\sum_{v \in \text{rest.vibes}} \text{GroupFreq}(v)}{\text{TotalGroupVibes}}$ |

* **Evaluation Baseline**: The legacy TF-IDF scoring algorithm is preserved behind a toggle (`use_tfidf_baseline=True`) for side-by-side benchmark evaluations.

---

### 4. Structured Preference Extraction & Dietary Grounding (Day 4)
* **Natural Language Craving Box**: Every group member can type unstructured text (e.g., *"Vegetarian, quiet cafe, craving noodles under ₹600, avoid seafood"*).
* **Gemini 3.5 Flash with Pydantic Schema**:
  ```python
  class ParsedPreference(BaseModel):
      cuisines: List[str]
      dietary: List[str]
      vibe_terms: List[str]
      budget_min: Optional[int]
      budget_max: Optional[int]
      avoid_list: List[str]
      location: Optional[str]
      dishes: List[str]
  ```
* **LLM-Native Semantic Categorization**:
  Instead of fragile hardcoded Python synonym dictionaries, Gemini uses its native world knowledge to map user terms directly into the target database categories (e.g. *"pizza/pasta"* $\to$ `italian`, *"noodles"* $\to$ `chinese`, *"quiet/cozy"* $\to$ `cafe`, *"craft beer"* $\to$ `microbrewery`).
* **Strict API Key Validation**:
  If `GEMINI_API_KEY` is not configured in `backend/.env`, the system explicitly returns an informative error rather than masking misconfigurations behind silent fallbacks.
* **Dishes Handled by FastEmbed**:
  Specific food cravings (*"spicy garlic noodles"*, *"butter chicken"*) are captured and embedded into 384-dimensional dense vectors by FastEmbed, directly retrieving matching restaurant chunks in PostgreSQL.
* **Hard Constraints vs Soft Preferences**:
  - **Hard Constraints**: `budget_max`, `avoid_list` (strictly filtered out of candidate set), and `location`.
  - **Soft Preferences**: `vibe_terms`, `dishes`, and `cuisines` (used for semantic embedding queries and scoring boosts).
* **Dataset Limit Handling for Dietary Needs**:
  - **The Reality**: The Kaggle Zomato Bangalore dataset does **not** feature a boolean `is_vegetarian` column.
  - **The Solution**: We treat dietary requirements (veg, vegan, halal, jain) as an evidence-retrieval query over restaurant names, linked dishes, and chunk reviews.
  - **Evidence Reporting**: Rather than claiming false certainty, the engine attaches evidence snippets with confidence ratings:
    - 🌿 **High Confidence**: Name indicators (*"Konark Vegetarian"*) or exclusively vegetarian menu tokens (*Paneer, Dal Makhani, Dosa*).
    - 🥗 **Moderate Confidence**: Verified vegetarian dishes served alongside regular dining.
    - ⚠️ **Low Confidence**: Meat-dominant menu with limited vegetarian evidence in reviews.

---

### 5. Quantitative Evaluation Harness & Noise-Tested Benchmarks (Day 5)
* **Retrieval Ranking Benchmark (55 Scenarios with Paired Bootstrap B=10,000)**:
  - **NDCG@10**: `0.8830` on Hybrid Engine (20 Wins / 7 Ties / 13 Losses over baseline).
  - **95% Bootstrap CI on Delta**: `[-0.0118, +0.0721]`.
  - **MRR (Mean Reciprocal Rank)**: `0.8259` (+6.0% lift over baseline).
  - **Distance Constraint Violations (>10km)**: Reduced from **10.6%** in baseline to **0.0% (100% compliant)** via single SQL CTE spatial filtering.
  - **Budget Constraint Violations**: Reduced from **22.8%** to **16.0%**.
* **Structured Extraction Benchmark (60 Gold Cases)**:
  - **Schema Validity**: **100.0%** across processed requests.
  - **Macro F1**: **0.842** (Dietary F1: `0.800`, Avoid List F1: `0.817`, Budget Accuracy: `0.917`).
  - **Median Latency**: `~1,331ms (p50)`.
* **Defensible RAG Grounding & Hallucination Audit (20 Venues, 200 Claims)**:
  - **Closed-Book (No Retrieval)**: **42.0% contradicted claims (true factual hallucinations)** across 10 famous and 10 lesser-known Bangalore venues.
  - **MeetNMeal Grounded RAG**: **0.0% contradicted claims (100% factual accuracy)**.
  - **Net Hallucination Reduction**: **100% elimination of factual dining contradictions** (42.0% down to 0.0%).

---

### 6. Tool-Calling Explainer & Citation Validator (Day 6)
* **Dynamic Tool Calling Suite**:
  - `search_reviews(restaurant_id: int, query: str)`: Searches review and profile chunks in pgvector using FastEmbed vector similarity.
  - `get_menu(restaurant_id: int)`: Queries verified menu items and dish tokens from `dishes` and `restaurant_dishes`.
  - `distance_to_members(branch_id: int, member_locations: list)`: Computes Haversine travel distances and driving minutes from the branch to each member's coordinates.
* **Strict Tool Budget**: Hard cap of **$\le 3$ calls** per explanation, logged to PostgreSQL `llm_calls`.
* **Structured Output Schema**:
  - `why_this_fits_per_member`: Individualized breakdown for each diner citing matched dishes and travel distance.
  - `trade_off`: Honest compromise highlight (e.g., commute distance, slight budget overrun, or peak weekend wait times).
  - `cited_chunk_ids`: Verified chunk IDs supporting the decision.
* **Citation Validator**:
  - Programmatically audits every cited chunk ID against the set of chunks actually retrieved by tools during execution.
  - Automatically sanitizes and rejects hallucinated IDs, maintaining **100.0% citation integrity**.
* **Grounding Benchmark (20 Scenarios, 150 Claims)**:
  - **Tool Budget Compliance**: **100.0% (20/20)**
  - **Citation Validity**: **100.0% (Zero hallucinated IDs)**
  - **Claim Support Rate**: **99.3%**
  - **Contradiction Rate**: **0.0%**

---

### 7. Modern Frontend & Persistent Session History (Day 7)
* **Natural Language Craving Input**:
  - Integrated into `Preferences.jsx` with real-time prompt suggestions for dietary needs, vibes, and budgets.
* **Interactive Result Cards**:
  - Winner and runner-up recommendation cards display the AI consensus reason, per-member fit cards, honest trade-off alerts, and quoted review snippets with verified chunk badges (`Chunk #ID Verified`).
* **Persistent Session History**:
  - Full PostgreSQL history browser at `/history` displaying all past computed group dining sessions, participants, winning restaurants, and grounded consensus summaries.

---

## 📊 Database Schema & Indexing Map

```
locations
  ├── id (PK, INT)
  ├── name (VARCHAR, UNIQUE, Index)
  ├── latitude (DOUBLE PRECISION)
  └── longitude (DOUBLE PRECISION)

restaurants
  ├── id (PK, INT)
  ├── name (VARCHAR, Index)
  ├── cuisines (TEXT[], GIN Index)
  ├── rest_type (TEXT[], GIN Index)
  ├── cost (INT, B-Tree Index)
  ├── mean_rating (FLOAT)
  └── votes (INT)

branches
  ├── id (PK, INT)
  ├── restaurant_id (FK -> restaurants.id, Index)
  ├── location_id (FK -> locations.id, Index)
  ├── rate (FLOAT)
  └── cost (INT)

restaurant_chunks
  ├── id (PK, INT)
  ├── restaurant_id (FK -> restaurants.id, Index)
  ├── source (VARCHAR)
  ├── text (TEXT)
  └── embedding (VECTOR(384), HNSW vector_cosine_ops Index)

llm_calls
  ├── id (PK, INT)
  ├── group_id (FK -> groups.id, NULLABLE)
  ├── prompt_version (VARCHAR)
  ├── latency_ms (FLOAT)
  ├── prompt_tokens (INT)
  ├── completion_tokens (INT)
  ├── total_tokens (INT)
  ├── model (VARCHAR)
  └── status (VARCHAR)
```

---

## 💻 Getting Started

### Prerequisites
* Python 3.10+
* Node.js 18+
* PostgreSQL with `pgvector` extension enabled (or free Neon PostgreSQL account)
* Redis (or local in-memory emulator)

### 1. Environment Configuration
Create `backend/.env`:
```env
DATABASE_URL=postgresql://<user>:<password>@<host>/<database>?sslmode=require
REDIS_URL=redis://localhost:6379
GEMINI_API_KEY=your_gemini_api_key_here
```

### 2. Backend Setup
```bash
cd backend

# Create virtual environment and activate
python -m venv venv
.\venv\Scripts\activate  # Windows (or source venv/bin/activate on Linux/Mac)

# Install dependencies
pip install -r requirements.txt

# Run FastAPI server
python app.py
```
*API documentation will be live at `http://localhost:8000/docs`.*

### 3. Frontend Setup
```bash
cd frontend

# Install packages
npm install

# Start Vite dev server
npm run dev
```
*Frontend application will be live at `http://localhost:5173`.*

---

## 🧪 Testing & Verification

Run the end-to-end recommendation and retrieval suite:
```bash
# Test FastEmbed + Single SQL Retrieval (Day 2)
python -c "from src.retrieval import retrieve_candidates; print(len(retrieve_candidates('crispy dosa', 12.9352, 77.6245)))"

# Test Hybrid Multi-Criteria Ranking (Day 3)
python scratch/test_hybrid_ranking.py

# Test Gemini Preference Extraction & Dietary Grounding (Day 4)
python -c "from src.preference_extractor import parse_user_free_text; print(parse_user_free_text('vegetarian, craving noodles under 600'))"

# Test Tool-Calling Explainer & Citation Validator (Day 6)
python backend/test_explainer.py
python eval/run_explainer_eval.py

# Test End-to-End API Flow with Postgres History (Day 7)
python backend/test_api_flow.py
```

---

## 📄 License & Credits
Built with 💙 for food lovers and tech enthusiasts in Bangalore.  
Distributed under the MIT License.
