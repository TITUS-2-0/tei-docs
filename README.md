# TEI Documentation RAG Chatbot

An AI-powered chatbot for querying the **TEI P5 Guidelines** using Retrieval-Augmented Generation (RAG) with Mistral AI.

## 🎯 Features

- 📖 **Search 1,600+ documentation pages** from TEI P5 Guidelines
- 💬 **Conversational interface** with memory (ask follow-up questions)
- 📚 **Source citations** for every answer
- 🎯 **TEI-specialized** prompts optimized for TEI concepts
- ⚡ **Powered by Mistral AI** (fast, high-quality, cost-effective)
- 🌐 **Web interface** using Streamlit
- 🔄 **Auto-download** latest TEI Guidelines from GitHub

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Mistral API key ([get one here](https://console.mistral.ai/))
- [just](https://github.com/casey/just) (optional, but recommended)

### Setup with `just`

```bash
# Install just (if not already installed)
# On Linux: cargo install just  or  brew install just

# 1. Clone/navigate to this directory
cd tei-docs

# 2. Set up environment
cp .env.example .env
# Edit .env and add your MISTRAL_API_KEY

# 3. Complete setup (install deps, download TEI, create database)
just setup

# 4. Launch the chatbot
just run
```

### Setup without `just`

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env and add your MISTRAL_API_KEY

# 4. Download TEI Guidelines
python download_tei.py

# 5. Create vector database (one-time, ~5-10 min)
python ingest.py

# 6. Launch chatbot
streamlit run app.py
```

Then open http://localhost:8501 in your browser!

## 📋 Available Commands (`just`)

```bash
just                  # Show all available commands
just install          # Install Python dependencies
just download         # Download latest TEI Guidelines from GitHub
just download 4.11.0  # Download specific version
just ingest           # Run ingestion pipeline (create vector DB)
just run              # Launch the Streamlit chatbot
just setup            # Complete setup (install + download latest + ingest)
just setup 4.11.0     # Setup with specific version
just check            # Check environment and dependencies
just rebuild          # Rebuild vector database from scratch
just clean-all        # Clean all data (vector DB + TEI files)
just dev              # Run with auto-reload for development
just info             # Show system information
```

## 🎓 Usage Examples

Once the chatbot is running, try asking:

- "What is the TEI header?"
- "How do I encode a person's name?"
- "What's the difference between `<div>` and `<p>`?"
- "How to mark up a manuscript description?"
- "What attributes does `<persName>` have?"
- "Explain the use of `<choice>` and `<sic>`/`<corr>`"
- "How do I encode stage directions in a play?"

The chatbot maintains conversation context, so you can ask follow-up questions!

## 📁 Project Structure

```
tei-docs/
├── app.py                  # Streamlit web interface
├── ingest.py              # Documentation ingestion pipeline
├── config.py              # Configuration settings
├── download_tei.py        # Download TEI from Zenodo
├── justfile               # Task automation
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create from .env.example)
├── .gitignore            # Git ignore rules
├── README.md             # This file
├── chroma_db/            # Vector database (generated)
└── tei-4.11.0/           # TEI documentation (downloaded)
    ├── doc/              # HTML documentation
    └── xml/              # Schema files
```

## ⚙️ Configuration

Edit [config.py](config.py) to customize:

```python
# LLM Model
LLM_MODEL = "mistral-large-latest"  # Options:
# - "mistral-large-latest"  (best quality)
# - "mistral-medium-latest" (balanced)
# - "open-mistral-7b"       (fastest, cheapest)

# Retrieval settings
RETRIEVAL_K = 5              # Number of document chunks to retrieve
CHUNK_SIZE = 1000            # Characters per chunk
CHUNK_OVERLAP = 200          # Overlap between chunks
```

## 💰 Cost Estimates

**One-time ingestion** (~1,600 documents):
- Embeddings: ~$1-2

**Per query**:
- ~$0.005-0.01

**Typical session** (10-20 questions): ~$0.10-0.20

Much cheaper than GPT-4!

## 🔄 Updating TEI Guidelines

TEI releases new versions periodically. To update:

```bash
# Download latest version
just download

# Download specific version
just download 4.11.0
# or
just download P5.4.11.0

# Rebuild vector database
just rebuild
```

Or manually:
```bash
python download_tei.py              # Latest
python download_tei.py 4.11.0       # Specific version
python ingest.py
```

After downloading a new version, update the `TEI_DOCS_PATH` in `.env` to point to the new directory (e.g., `./tei-4.12.0/doc/tei-p5-doc/en/html`).

The download script fetches releases from the official [TEIC/TEI GitHub repository](https://github.com/TEIC/TEI/releases).

## 🛠️ Development

### Running in Development Mode

```bash
just dev             # Auto-reloads on file changes
```

### Checking System Status

```bash
just check           # Verify environment setup
just info            # Show version information
```

### Adding Custom TEI Resources

To add slides, tutorials, or other materials:

1. Place HTML files in a directory
2. Update `TEI_DOCS_PATH` in `config.py` or `.env`
3. Run `just rebuild`

The system will process additional documents and merge them into the vector store.

## 🐛 Troubleshooting

### "MISTRAL_API_KEY not found"
Create `.env` file from `.env.example` and add your Mistral API key.

### "Vector store not found"
Run `just ingest` (or `python ingest.py`) to create the vector database.
 from GitHub.

To download a specific version:
```bash
just download 4.11.0
```
### "No TEI documentation found"
Run `just download` (or `python download_tei.py`) to download TEI Guidelines.

### Poor answer quality
- Try increasing `RETRIEVAL_K` in `config.py` (retrieves more context)
- Use `mistral-large-latest` model for best quality
- Check that ingestion completed successfully

### TEI GitHub Releases**: https://github.com/TEIC/TEI/releases
- **Slow responses
- Use `open-mistral-7b` for faster (but slightly lower quality) responses
- Reduce `RETRIEVAL_K` to retrieve fewer documents

## 📚 Resources

- **TEI Guidelines**: https://tei-c.org/guidelines/
- **Mistral AI**: https://mistral.ai/
- **LangChain**: https://python.langchain.com/
- **Streamlit**: https://streamlit.io/
- **ChromaDB**: https://docs.trychroma.com/

## 📝 License

This tool processes the TEI Guidelines documentation. Please refer to the [TEI Consortium](https://tei-c.org/) for documentation licensing.

## 🤝 Contributing

To add features or fix bugs:

1. Make your changes
2. Test with `just check` and `just run`
3. Submit a pull request

## 💡 Tips

- **First query is slower** - the system loads models into memory
- **Use follow-up questions** - the chatbot remembers conversation context
- **Check sources** - every answer shows which docs were used
- **Rebuild periodically** - after major TEI updates, rebuild the vector DB

---

Built with ❤️ for the TEI community
