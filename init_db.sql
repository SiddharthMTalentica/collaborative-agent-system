-- Initialize PostgreSQL database with pgvector extension

-- Create extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create helper functions
CREATE OR REPLACE FUNCTION cosine_similarity(a vector, b vector)
RETURNS float AS $$
BEGIN
    RETURN 1 - (a <=> b);
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Create function for vector search
CREATE OR REPLACE FUNCTION search_similar_vectors(
    query_embedding vector(1536),
    similarity_threshold float DEFAULT 0.7,
    max_results int DEFAULT 5
)
RETURNS TABLE (
    id uuid,
    similarity float
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        e.id,
        cosine_similarity(e.embedding, query_embedding) as similarity
    FROM episodic_memory e
    WHERE cosine_similarity(e.embedding, query_embedding) >= similarity_threshold
    ORDER BY similarity DESC
    LIMIT max_results;
END;
$$ LANGUAGE plpgsql;

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE agentdb TO "user";
