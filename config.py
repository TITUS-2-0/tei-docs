"""Configuration for Mistral API."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Paths
BASE_DIR = Path(__file__).parent
TEI_DOCS_PATH = os.getenv("TEI_DOCS_PATH", "./tei-4.11.0/doc/tei-p5-doc/en/html")
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")

# API Keys
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")

# Embedding settings - using Mistral
EMBEDDING_MODEL = "mistral-embed"  # Mistral's embedding model
EMBEDDING_DIMENSION = 1024  # for mistral-embed

# LLM settings - using Mistral
LLM_MODEL = "mistral-large-latest"  # or "mistral-medium-latest", "open-mistral-7b"
LLM_TEMPERATURE = 0.1
LLM_MAX_TOKENS = 2000

# Chunking settings
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# Retrieval settings
RETRIEVAL_K = 5
RETRIEVAL_SEARCH_TYPE = "similarity"  # or "mmr"
MMR_DIVERSITY = 0.3

# Collection name
COLLECTION_NAME = "tei_documentation"
