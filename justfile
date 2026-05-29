# TEI Documentation Chatbot - Justfile
# Run `just` to see all available commands

# Default recipe to display help
default:
    @just --list

# Install Python dependencies
install:
    pip install -r requirements.txt

# Download/update TEI Guidelines from GitHub
download VERSION="":
    #!/usr/bin/env bash
    if [ -z "{{VERSION}}" ]; then
        python download_tei.py
    else
        python download_tei.py "{{VERSION}}"
    fi

# Run ingestion pipeline (create vector database)
ingest:
    python ingest.py

# Launch the Streamlit chatbot
run:
    streamlit run app.py

# Full setup: install deps, download TEI, and ingest
setup VERSION="": install
    #!/usr/bin/env bash
    if [ -z "{{VERSION}}" ]; then
        just download
    else
        just download "{{VERSION}}"
    fi
    just ingest
    echo "✓ Setup complete! Run 'just run' to start the chatbot."

# Clean vector database
clean-db:
    rm -rf chroma_db/
    @echo "✓ Vector database removed"

# Clean downloaded TEI files
clean-tei:
    rm -rf tei-*/
    @echo "✓ TEI guidelines removed"

# Clean everything (database and TEI files)
clean-all: clean-db clean-tei
    @echo "✓ All data cleaned"

# Rebuild vector database (clean + ingest)
rebuild: clean-db ingest
    @echo "✓ Vector database rebuilt"

# Check environment and dependencies
check:
    @echo "Checking environment..."
    @python --version
    @echo ""
    @ls -d tei-* 2>/dev/null | head -1 | xargs -I {} echo "✓ TEI guidelines found: {}
    @test -f .env && echo "✓ .env exists" || echo "❌ .env not found (copy from .env.example)"
    @echo ""
    @echo "Checking MISTRAL_API_KEY..."
    @grep -q "MISTRAL_API_KEY=" .env && echo "✓ MISTRAL_API_KEY present" || echo "❌ MISTRAL_API_KEY not set"
    @echo ""
    @echo "Checking TEI guidelines..."
    @test -d tei-4.11.0 && echo "✓ TEI guidelines found (tei-4.11.0)" || echo "⚠️  TEI guidelines not found - run 'just download'"
    @echo ""
    @echo "Checking vector database..."
    @test -d chroma_db && echo "✓ Vector database exists" || echo "⚠️  Vector database not found - run 'just ingest'"

# Show configuration
config:
    @echo "Configuration:"
    @echo "=============="
    @grep -v "^#" .env 2>/dev/null | grep -v "^$" || echo "No .env file"

# Start development with auto-reload
dev:
    streamlit run app.py --server.runOnSave true

# Run in production mode (disable dev features)
prod:
    streamlit run app.py --server.headless true --server.port 8501

# Test the chatbot with a sample query (CLI mode - not implemented yet)
test-query QUERY="What is the TEI header?":
    @echo "Testing query: {{QUERY}}"
    @echo "Note: CLI testing not implemented yet. Use 'just run' to start the web interface."

# Update dependencies
update:
    pip install -U -r requirements.txt

# Show system info
info:
    @echo "System Information"
    @echo "=================="
    @python --version
    @pip --version
    @echo ""
    @python -c "import langchain; print(f'LangChain: {langchain.__version__}')"
    @python -c "import streamlit; print(f'Streamlit: {streamlit.__version__}')"
    @echo ""
    @echo "Mistral API Key: $$(grep MISTRAL_API_KEY .env 2>/dev/null | head -c 30)..." || echo "Not set"
