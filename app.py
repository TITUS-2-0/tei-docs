"""Streamlit web interface using Mistral API."""

import streamlit as st
from pathlib import Path
from typing import List, Dict

from langchain_chroma import Chroma
from langchain_mistralai import MistralAIEmbeddings, ChatMistralAI
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate
from langchain_core.documents import Document

import config


# Page configuration
st.set_page_config(
    page_title="TEI Documentation Assistant (Mistral)",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)


class TEIQueryEngine:
    """RAG query engine for TEI documentation using Mistral API."""
    
    def __init__(self):
        """Initialize the query engine with Mistral."""
        self.embeddings = MistralAIEmbeddings(
            model=config.EMBEDDING_MODEL,
            mistral_api_key=config.MISTRAL_API_KEY
        )
        
        self.vector_store = Chroma(
            collection_name=config.COLLECTION_NAME,
            embedding_function=self.embeddings,
            persist_directory=config.CHROMA_PERSIST_DIR
        )
        
        self.llm = ChatMistralAI(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
            mistral_api_key=config.MISTRAL_API_KEY
        )
        
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
        
        self._setup_chain()
    
    def _setup_chain(self):
        """Set up the conversational retrieval chain."""
        prompt_template = """You are an expert assistant for the Text Encoding Initiative (TEI) P5 Guidelines. 
Your role is to help users understand TEI concepts, elements, attributes, and best practices.

Use the following pieces of context from the TEI documentation to answer the question at the end.
If you don't know the answer based on the provided context, say so - don't make up information.
Always cite the source when referencing specific elements or guidelines.

When discussing TEI elements:
- Mention the element name clearly (e.g., <teiHeader>, <div>, <p>)
- Explain its purpose and typical use cases
- Include relevant attributes when appropriate
- Provide examples if available in the context

Context from TEI documentation:
{context}

Question: {question}

Helpful Answer:"""
        
        PROMPT = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )
        
        retriever = self.vector_store.as_retriever(
            search_type=config.RETRIEVAL_SEARCH_TYPE,
            search_kwargs={
                "k": config.RETRIEVAL_K,
            }
        )
        
        if config.RETRIEVAL_SEARCH_TYPE == "mmr":
            retriever.search_kwargs["lambda_mult"] = config.MMR_DIVERSITY
        
        self.chain = ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=retriever,
            memory=self.memory,
            return_source_documents=True,
            combine_docs_chain_kwargs={"prompt": PROMPT},
            verbose=False
        )
    
    def query_with_sources(self, question: str) -> tuple[str, List[Dict]]:
        """Query and return answer with formatted sources."""
        result = self.chain.invoke({"question": question})
        
        sources = []
        for i, doc in enumerate(result["source_documents"], 1):
            sources.append({
                "index": i,
                "title": doc.metadata.get("title", "Unknown"),
                "path": doc.metadata.get("relative_path", "Unknown"),
                "preview": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content
            })
        
        return result["answer"], sources
    
    def reset_conversation(self):
        """Clear conversation memory."""
        self.memory.clear()


def initialize_engine():
    """Initialize the query engine (cached)."""
    if "engine" not in st.session_state:
        with st.spinner("Loading TEI documentation..."):
            st.session_state.engine = TEIQueryEngine()
    return st.session_state.engine


def initialize_session_state():
    """Initialize session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "show_sources" not in st.session_state:
        st.session_state.show_sources = True


def display_message(role: str, content: str, sources=None):
    """Display a chat message."""
    with st.chat_message(role):
        st.markdown(content)
        
        if sources and st.session_state.show_sources:
            with st.expander(f"📚 Sources ({len(sources)})", expanded=False):
                for source in sources:
                    st.markdown(f"**{source['index']}. {source['title']}**")
                    st.caption(f"Path: `{source['path']}`")
                    with st.container():
                        st.text(source['preview'])
                    st.divider()


def main():
    """Main Streamlit app."""
    initialize_session_state()
    
    # Sidebar
    with st.sidebar:
        st.title("⚙️ Settings")
        
        st.markdown("---")
        st.markdown("### About")
        st.markdown("""
        This chatbot helps you navigate the **TEI P5 Guidelines** using **Mistral AI**.
        
        **Features:**
        - 📖 Search 1,600+ documentation pages
        - 💬 Conversational interface with memory
        - 📚 Source citations for every answer
        - 🎯 Specialized for TEI concepts
        - ⚡ Powered by Mistral API
        """)
        
        st.markdown("---")
        st.markdown("### Configuration")
        
        st.session_state.show_sources = st.checkbox(
            "Show sources",
            value=st.session_state.show_sources,
            help="Display source documents with each answer"
        )
        
        st.markdown("---")
        st.markdown("### Stats")
        st.metric("Model", config.LLM_MODEL)
        st.metric("Embedding Model", config.EMBEDDING_MODEL)
        st.metric("Retrieval K", config.RETRIEVAL_K)
        
        st.markdown("---")
        if st.button("🔄 Reset Conversation", use_container_width=True):
            st.session_state.messages = []
            if "engine" in st.session_state:
                st.session_state.engine.reset_conversation()
            st.rerun()
        
        st.markdown("---")
        st.markdown("### Example Questions")
        examples = [
            "What is the TEI header?",
            "How do I encode a person's name?",
            "What's the difference between <div> and <p>?",
            "How to mark up a manuscript description?",
            "What attributes does <persName> have?",
        ]
        
        for example in examples:
            if st.button(f"💡 {example}", use_container_width=True, key=f"example_{example}"):
                st.session_state.user_input = example
                st.rerun()
    
    # Main content
    st.title("📚 TEI Documentation Assistant")
    st.markdown("Ask questions about the Text Encoding Initiative P5 Guidelines • Powered by **Mistral AI**")
    
    # Check if vector store exists
    if not Path(config.CHROMA_PERSIST_DIR).exists():
        st.error("⚠️ Vector store not found. Please run `python ingest_mistral.py` first to index the documentation.")
        st.stop()
    
    # Check API key
    if not config.MISTRAL_API_KEY:
        st.error("⚠️ MISTRAL_API_KEY not found in .env file")
        st.stop()
    
    # Initialize engine
    try:
        engine = initialize_engine()
    except Exception as e:
        st.error(f"❌ Error initializing query engine: {e}")
        st.stop()
    
    # Display chat history
    for message in st.session_state.messages:
        display_message(
            message["role"],
            message["content"],
            message.get("sources")
        )
    
    # Handle example question from sidebar
    if hasattr(st.session_state, 'user_input'):
        question = st.session_state.user_input
        del st.session_state.user_input
        
        # Add user message
        st.session_state.messages.append({"role": "user", "content": question})
        display_message("user", question)
        
        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Searching documentation..."):
                try:
                    answer, sources = engine.query_with_sources(question)
                    
                    st.markdown(answer)
                    
                    # Display sources
                    if sources and st.session_state.show_sources:
                        with st.expander(f"📚 Sources ({len(sources)})", expanded=False):
                            for source in sources:
                                st.markdown(f"**{source['index']}. {source['title']}**")
                                st.caption(f"Path: `{source['path']}`")
                                with st.container():
                                    st.text(source['preview'])
                                st.divider()
                    
                    # Add to messages
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources if st.session_state.show_sources else None
                    })
                    
                except Exception as e:
                    error_msg = f"❌ Error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
    
    # Chat input
    if prompt := st.chat_input("Ask about TEI..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        display_message("user", prompt)
        
        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Searching documentation..."):
                try:
                    answer, sources = engine.query_with_sources(prompt)
                    
                    st.markdown(answer)
                    
                    # Display sources
                    if sources and st.session_state.show_sources:
                        with st.expander(f"📚 Sources ({len(sources)})", expanded=False):
                            for source in sources:
                                st.markdown(f"**{source['index']}. {source['title']}**")
                                st.caption(f"Path: `{source['path']}`")
                                with st.container():
                                    st.text(source['preview'])
                                st.divider()
                    
                    # Add to messages
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources if st.session_state.show_sources else None
                    })
                    
                except Exception as e:
                    error_msg = f"❌ Error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
        
        st.rerun()


if __name__ == "__main__":
    main()
