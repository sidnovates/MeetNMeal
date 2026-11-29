-- MeetNMeal PostgreSQL + pgvector Database Schema (Day 1)
-- Requires pgvector extension (PostgreSQL 16)

-- 1. Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. Locations (Bangalore localities with lat/lng coordinates)
CREATE TABLE IF NOT EXISTS locations (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Restaurants (Unique brands/entities, ~6.6k records)
CREATE TABLE IF NOT EXISTS restaurants (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    cuisines TEXT[] NOT NULL DEFAULT '{}',
    rest_type TEXT[] NOT NULL DEFAULT '{}',
    cost INTEGER,
    mean_rating NUMERIC(3, 2),
    votes INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 4. Branches (Physical branches of brands across locations, ~26k records)
CREATE TABLE IF NOT EXISTS branches (
    id SERIAL PRIMARY KEY,
    original_restaurant_id INTEGER,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE RESTRICT,
    address TEXT,
    rate NUMERIC(3, 2),
    votes INTEGER DEFAULT 0,
    cost INTEGER,
    online_order BOOLEAN DEFAULT FALSE,
    book_table BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 5. Dishes and Association Table (from dish_liked)
CREATE TABLE IF NOT EXISTS dishes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    normalized_name VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS restaurant_dishes (
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    dish_id INTEGER NOT NULL REFERENCES dishes(id) ON DELETE CASCADE,
    PRIMARY KEY (restaurant_id, dish_id)
);

-- 6. Restaurant Chunks (Vector Embeddings for Reviews, Menus, Profiles)
-- Embeddings: 384-dimensional dense vectors (sentence-transformers / all-MiniLM-L6-v2)
CREATE TABLE IF NOT EXISTS restaurant_chunks (
    id SERIAL PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    source VARCHAR(50) NOT NULL CHECK (source IN ('review', 'menu', 'profile')),
    text TEXT NOT NULL,
    embedding vector(384),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 7. Groups (Durable Group Sessions)
CREATE TABLE IF NOT EXISTS groups (
    id VARCHAR(64) PRIMARY KEY,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 8. Participants (Members joining a group)
CREATE TABLE IF NOT EXISTS participants (
    id VARCHAR(64) PRIMARY KEY,
    group_id VARCHAR(64) NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    name VARCHAR(255),
    ready BOOLEAN DEFAULT FALSE,
    joined_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 9. Preferences (Raw text input plus parsed structured JSONB)
CREATE TABLE IF NOT EXISTS preferences (
    id SERIAL PRIMARY KEY,
    participant_id VARCHAR(64) NOT NULL REFERENCES participants(id) ON DELETE CASCADE,
    group_id VARCHAR(64) NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    raw_text TEXT,
    parsed JSONB NOT NULL,
    submitted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 10. Recommendations (Durable history of group recommendation results)
CREATE TABLE IF NOT EXISTS recommendations (
    id SERIAL PRIMARY KEY,
    group_id VARCHAR(64) NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    restaurant_id INTEGER REFERENCES restaurants(id) ON DELETE SET NULL,
    branch_id INTEGER REFERENCES branches(id) ON DELETE SET NULL,
    rank INTEGER NOT NULL,
    score_breakdown JSONB NOT NULL,
    explanation TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 11. LLM Calls (Telemetry for prompt version, latency, tokens, tool calls)
CREATE TABLE IF NOT EXISTS llm_calls (
    id SERIAL PRIMARY KEY,
    group_id VARCHAR(64) REFERENCES groups(id) ON DELETE SET NULL,
    prompt_version VARCHAR(50),
    latency_ms DOUBLE PRECISION,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_tokens INTEGER,
    tool_calls JSONB DEFAULT '[]'::jsonb,
    model VARCHAR(100),
    status VARCHAR(50) DEFAULT 'success',
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────
-- INDEXES
-- ─────────────────────────────────────────────────────────────

-- HNSW Vector Index on restaurant_chunks embeddings using Cosine Distance
CREATE INDEX IF NOT EXISTS idx_restaurant_chunks_embedding_hnsw 
ON restaurant_chunks USING hnsw (embedding vector_cosine_ops);

-- GIN Indexes on cuisines and rest_type array columns
CREATE INDEX IF NOT EXISTS idx_restaurants_cuisines_gin 
ON restaurants USING gin (cuisines);

CREATE INDEX IF NOT EXISTS idx_restaurants_rest_type_gin 
ON restaurants USING gin (rest_type);

-- B-Tree Index on cost
CREATE INDEX IF NOT EXISTS idx_restaurants_cost_btree 
ON restaurants (cost);

CREATE INDEX IF NOT EXISTS idx_branches_cost_btree 
ON branches (cost);

-- Index on branches by location and restaurant
CREATE INDEX IF NOT EXISTS idx_branches_location_id 
ON branches (location_id);

CREATE INDEX IF NOT EXISTS idx_branches_restaurant_id 
ON branches (restaurant_id);

-- Foreign Key Lookup Indexes
CREATE INDEX IF NOT EXISTS idx_restaurant_chunks_restaurant_id 
ON restaurant_chunks (restaurant_id);

CREATE INDEX IF NOT EXISTS idx_restaurant_dishes_dish_id 
ON restaurant_dishes (dish_id);

CREATE INDEX IF NOT EXISTS idx_participants_group_id 
ON participants (group_id);

CREATE INDEX IF NOT EXISTS idx_preferences_group_id 
ON preferences (group_id);

CREATE INDEX IF NOT EXISTS idx_recommendations_group_id 
ON recommendations (group_id);

CREATE INDEX IF NOT EXISTS idx_llm_calls_group_id 
ON llm_calls (group_id);
