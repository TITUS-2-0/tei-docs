"""Ingest TEI documentation using Mistral API."""

import os
from pathlib import Path
from typing import List
from tqdm import tqdm

from bs4 import BeautifulSoup
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_mistralai import MistralAIEmbeddings

import config


class HTMLParser:
    """Custom HTML parser for TEI documentation."""
    
    @staticmethod
    def parse_tei_html(file_path: Path) -> Document:
        """Parse a single TEI HTML file and extract meaningful content."""
        # Resolve to absolute path
        abs_path = file_path.resolve()
        
        with open(abs_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'lxml')
        
        # Extract title
        title = soup.find('title')
        title_text = title.get_text(strip=True) if title else abs_path.stem
        
        # Remove script, style, nav elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        
        # Get main content - TEI docs typically use specific div classes
        main_content = soup.find('div', class_='main') or soup.find('main') or soup.find('body')
        
        if main_content:
            # Extract text while preserving some structure
            text = main_content.get_text(separator='\n', strip=True)
        else:
            text = soup.get_text(separator='\n', strip=True)
        
        # Clean up excessive whitespace
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        text = '\n'.join(lines)
        
        # Create metadata with proper path handling
        try:
            rel_path = abs_path.relative_to(config.BASE_DIR.resolve())
        except ValueError:
            # If can't compute relative path, use the path from docs root
            rel_path = abs_path.relative_to(Path(config.TEI_DOCS_PATH).resolve().parent.parent.parent)
        
        metadata = {
            'source': str(abs_path),
            'title': title_text,
            'relative_path': str(rel_path),
        }
        
        # Try to extract element/attribute name from filename
        filename = abs_path.stem
        if filename.startswith('ref-'):
            element_name = filename.replace('ref-', '')
            metadata['element'] = element_name
            metadata['type'] = 'reference'
        elif filename.startswith('examples-'):
            metadata['type'] = 'example'
        
        return Document(page_content=text, metadata=metadata)


def load_tei_documents(docs_path: str) -> List[Document]:
    """Load all HTML documents from TEI documentation directory."""
    docs_path = Path(docs_path)
    
    if not docs_path.exists():
        raise ValueError(f"Documentation path does not exist: {docs_path}")
    
    print(f"Loading documents from: {docs_path}")
    
    # Find all HTML files
    html_files = list(docs_path.rglob("*.html"))
    print(f"Found {len(html_files)} HTML files")
    
    # Parse each file
    documents = []
    for html_file in tqdm(html_files, desc="Parsing HTML files"):
        try:
            doc = HTMLParser.parse_tei_html(html_file)
            if doc.page_content.strip():  # Only add if there's actual content
                documents.append(doc)
        except Exception as e:
            print(f"Error parsing {html_file}: {e}")
    
    print(f"Successfully parsed {len(documents)} documents")
    return documents


def chunk_documents(documents: List[Document]) -> List[Document]:
    """Split documents into chunks for embedding."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    print(f"Splitting {len(documents)} documents into chunks...")
    chunks = text_splitter.split_documents(documents)
    print(f"Created {len(chunks)} chunks")
    
    return chunks


def create_vector_store(chunks: List[Document]) -> Chroma:
    """Create and persist ChromaDB vector store using Mistral embeddings."""
    print(f"Creating embeddings and vector store using Mistral API...")
    print(f"Using model: {config.EMBEDDING_MODEL}")
    
    embeddings = MistralAIEmbeddings(
        model=config.EMBEDDING_MODEL,
        mistral_api_key=config.MISTRAL_API_KEY
    )
    
    # Test connection
    try:
        test_embedding = embeddings.embed_query("test")
        print(f"✓ Successfully connected to Mistral API (embedding dimension: {len(test_embedding)})")
    except Exception as e:
        print(f"❌ Error connecting to Mistral: {e}")
        print(f"\nMake sure:")
        print(f"  1. MISTRAL_API_KEY is set in .env")
        print(f"  2. You have Mistral API access")
        raise
    
    # Create vector store
    print(f"Embedding {len(chunks)} chunks...")
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=config.COLLECTION_NAME,
        persist_directory=config.CHROMA_PERSIST_DIR
    )
    
    print(f"Vector store created and persisted to: {config.CHROMA_PERSIST_DIR}")
    return vector_store


def main():
    """Main ingestion pipeline."""
    print("=" * 70)
    print("TEI Documentation Ingestion Pipeline (Mistral API)")
    print("=" * 70)
    
    # Check for API key
    if not config.MISTRAL_API_KEY:
        raise ValueError("MISTRAL_API_KEY not found in environment variables")
    
    # Load documents
    documents = load_tei_documents(config.TEI_DOCS_PATH)
    
    if not documents:
        raise ValueError("No documents loaded. Check your TEI_DOCS_PATH")
    
    # Chunk documents
    chunks = chunk_documents(documents)
    
    # Create vector store
    vector_store = create_vector_store(chunks)
    
    print("\n" + "=" * 70)
    print("✓ Ingestion complete!")
    print(f"  - Total documents: {len(documents)}")
    print(f"  - Total chunks: {len(chunks)}")
    print(f"  - Vector store: {config.CHROMA_PERSIST_DIR}")
    print("=" * 70)
    
    # Test query
    print("\nTesting retrieval with sample query...")
    results = vector_store.similarity_search("What is a TEI header?", k=3)
    print(f"\nFound {len(results)} results for 'What is a TEI header?'")
    if results:
        print(f"\nTop result preview:")
        print(f"Title: {results[0].metadata.get('title', 'N/A')}")
        print(f"Content preview: {results[0].page_content[:200]}...")


if __name__ == "__main__":
    main()
