#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────
#  seed.sh — Wait for Neo4j, then seed the knowledge graph
# ──────────────────────────────────────────────────────────
set -euo pipefail

NEO4J_URI="${NEO4J_URI:-bolt://localhost:7687}"
MAX_RETRIES=30
RETRY_INTERVAL=2

echo "⏳  Waiting for Neo4j at ${NEO4J_URI}..."

for i in $(seq 1 $MAX_RETRIES); do
    if python3 -c "
from neo4j import GraphDatabase
d = GraphDatabase.driver('${NEO4J_URI}', auth=('${NEO4J_USER:-neo4j}', '${NEO4J_PASSWORD:-password123}'))
d.verify_connectivity()
d.close()
print('connected')
" 2>/dev/null; then
        echo "✅  Neo4j is ready!"
        break
    fi

    if [ "$i" -eq "$MAX_RETRIES" ]; then
        echo "❌  Neo4j not reachable after $MAX_RETRIES attempts. Exiting."
        exit 1
    fi

    echo "  Attempt $i/$MAX_RETRIES — retrying in ${RETRY_INTERVAL}s..."
    sleep $RETRY_INTERVAL
done

echo "🌱  Seeding the knowledge graph..."
python3 -m services.graph_seeder

echo "🎉  Done! Graph is ready."
