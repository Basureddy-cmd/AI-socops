#!/usr/bin/env python3
"""
RAG Server - SOC Intelligence Assistant
Provides AI-powered incident analysis using ChromaDB + Ollama
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add backend to path BEFORE any backend imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import requests
import logging
from datetime import datetime, timedelta
from functools import lru_cache

# Import backend services (with fallback if DB not available)
try:
    from services.unified_alert_service import unified_alert_service
except Exception as e:
    print(f"Warning: Could not import unified_alert_service: {e}")
    unified_alert_service = None

try:
    from services.incident_manager import IncidentManager
    incident_manager = IncidentManager()
except Exception as e:
    print(f"Warning: Could not import IncidentManager: {e}")
    incident_manager = None

# RAG imports
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.llms import Ollama
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = (os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434").rstrip("/")
RAG_LLM_MODEL = os.getenv("RAG_LLM_MODEL", "qwen2.5:7b-instruct-q4_K_M")
RAG_INVESTIGATION_MODEL = os.getenv("RAG_INVESTIGATION_MODEL", RAG_LLM_MODEL)
RAG_EMBEDDING_BACKEND = (os.getenv("RAG_EMBEDDING_BACKEND") or "huggingface").strip().lower()
RAG_EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# Initialize FastAPI
app = FastAPI(title="SOC RAG Server", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://192.168.3.179:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class OllamaEmbeddingFunction:
    """Minimal embedding adapter so Chroma can use a local Ollama embedding model."""

    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def _embed(self, text: str) -> List[float]:
        response = requests.post(
            f"{self.base_url}/api/embeddings",
            json={"model": self.model, "prompt": text},
            timeout=60,
        )
        response.raise_for_status()
        payload = response.json()
        embedding = payload.get("embedding")
        if not embedding:
            raise ValueError(f"No embedding returned by Ollama model '{self.model}'")
        return embedding

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)


def build_embedding_function():
    """Choose embedding backend from env so local Ollama models can be used without code edits."""
    if RAG_EMBEDDING_BACKEND == "ollama":
        logger.info("Using Ollama embeddings model: %s", RAG_EMBEDDING_MODEL)
        return OllamaEmbeddingFunction(OLLAMA_BASE_URL, RAG_EMBEDDING_MODEL)

    logger.info("Using HuggingFace embeddings model: %s", RAG_EMBEDDING_MODEL)
    return HuggingFaceEmbeddings(
        model_name=RAG_EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
    )


# RAG components
embedding = build_embedding_function()

# Initialize ChromaDB
vector_db = Chroma(
    persist_directory="./rag_db",
    embedding_function=embedding,
    collection_name="soc_intelligence"
)

# Initialize Ollama LLM
llm = Ollama(
    model=RAG_LLM_MODEL,
    temperature=0.1,
    top_p=0.9,
    repeat_penalty=1.1,
    base_url=OLLAMA_BASE_URL,
)

# Wazuh configuration
WAZUH_API = "https://103.139.59.211:55000"
WAZUH_AUTH = ("wazuh", "Lm29g9qgX6CPnRDDzVsmcnuS+yxqiVLV")

# Text splitter for documents
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
)

# Pydantic models
class QueryRequest(BaseModel):
    query: str
    hours: Optional[int] = 24
    use_correlation: Optional[bool] = True

class DocumentRequest(BaseModel):
    text: str
    metadata: Optional[Dict[str, Any]] = None

class QueryResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    context: str
    correlation_context: Optional[Dict[str, Any]] = None

class IngestResponse(BaseModel):
    status: str
    alerts_processed: int
    incidents_created: int
    documents_added: int
    correlation_stats: Dict[str, Any]


@lru_cache(maxsize=1)
def get_ollama_models() -> List[Dict[str, Any]]:
    """Best-effort model inventory from the local Ollama daemon."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
        response.raise_for_status()
        payload = response.json()
        return payload.get("models", []) or []
    except Exception as exc:
        logger.warning("Could not fetch Ollama models from %s: %s", OLLAMA_BASE_URL, exc)
        return []

# Helper functions
def fetch_wazuh_alerts(hours: int = 24) -> List[Dict[str, Any]]:
    """Fetch alerts from Wazuh API"""
    try:
        url = f"{WAZUH_API}/alerts?limit=100&offset=0"
        if hours:
            url += f"&date=now-{hours}h"
        
        response = requests.get(url, auth=WAZUH_AUTH, verify=False, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        return data.get("data", {}).get("affected_items", [])
        
    except Exception as e:
        logger.error(f"Error fetching Wazuh alerts: {e}")
        return []

def create_document_from_incident(incident: Dict[str, Any]) -> Document:
    """Create RAG document from correlated incident"""
    content = f"""
    Incident Analysis Report
    
    Incident ID: {incident.get('id', 'Unknown')}
    Attack Type: {incident.get('attack_type', 'Unknown')}
    Confidence Score: {incident.get('confidence_score', 0)}
    Risk Score: {incident.get('risk_score', 0)}
    Description: {incident.get('description', 'No description')}
    MITRE Techniques: {incident.get('mitre_techniques', [])}
    Created At: {incident.get('created_at', 'Unknown')}
    
    Analysis:
    This incident represents a {incident.get('attack_type', 'unknown')} security event 
    with {incident.get('confidence_score', 0)}% confidence and risk score of {incident.get('risk_score', 0)}.
    The incident involves {len(incident.get('timeline', []))} related events and affects 
    {len(incident.get('target_hosts', []))} systems.
    """
    
    # Create rich metadata with no None values
    metadata = {
        "incident_id": incident.get('id') or 'unknown',
        "attack_type": incident.get('attack_type') or 'unknown',
        "confidence_score": incident.get('confidence_score') or 0,
        "risk_score": incident.get('risk_score') or 0,
        "source_ips": incident.get('source_ips') or [],
        "target_hosts": incident.get('target_hosts') or [],
        "timeline_events": len(incident.get('timeline') or []),
        "mitre_techniques": incident.get('mitre_techniques') or [],
        "attack_pattern": incident.get('attack_pattern') or 'unknown',
        "created_at": incident.get('created_at') or 'unknown',
        "document_type": "incident_analysis"
    }
    
    return Document(page_content=content, metadata=metadata)

def create_document_from_alert(alert: Dict[str, Any]) -> Document:
    """Create RAG document from individual alert"""
    content = f"""
    Wazuh Alert
    
    Rule ID: {alert.get('rule', {}).get('id', 'Unknown')}
    Level: {alert.get('rule', {}).get('level', 'Unknown')}
    Description: {alert.get('rule', {}).get('description', 'No description')}
    
    Agent: {alert.get('agent', {}).get('name', 'Unknown')}
    Timestamp: {alert.get('timestamp', 'Unknown')}
    
    Full Log: {alert.get('full_log', 'No log data')}
    
    Data: {alert.get('data', {})}
    """
    
    # Create metadata with no None values
    metadata = {
        "alert_id": alert.get('id') or 'unknown',
        "rule_id": alert.get('rule', {}).get('id') or 'unknown',
        "level": alert.get('rule', {}).get('level') or 0,
        "agent_name": alert.get('agent', {}).get('name') or 'unknown',
        "timestamp": alert.get('timestamp') or 'unknown',
        "document_type": "wazuh_alert"
    }
    
    return Document(page_content=content, metadata=metadata)

def generate_soc_prompt(query: str, context: str, correlation_context: Optional[Dict] = None) -> str:
    """Generate SOC-specific prompt with correlation context"""
    base_prompt = f"""
    You are an expert SOC (Security Operations Center) analyst with deep knowledge of:
    - Wazuh security monitoring
    - MITRE ATT&CK framework
    - Incident response procedures
    - Threat hunting techniques
    - Security correlation analysis
    
    CONTEXT FROM SIMILAR INCIDENTS:
    {context}
    
    CURRENT QUERY:
    {query}
    
    Provide a comprehensive analysis that includes:
    1. Clear explanation of what happened
    2. Severity assessment (Low/Medium/High/Critical)
    3. MITRE ATT&CK technique mapping (if applicable)
    4. Potential impact on the organization
    5. Recommended immediate actions
    6. Follow-up investigation steps
    7. Prevention recommendations
    
    Format your response as a professional SOC analyst report.
    """
    
    if correlation_context:
        correlation_info = f"""
        
        CORRELATION ENGINE INSIGHTS:
        - Attack Type: {correlation_context.get('attack_type', 'Unknown')}
        - Confidence: {correlation_context.get('confidence_score', 0)}%
        - Risk Score: {correlation_context.get('risk_score', 0)}
        - Related Events: {correlation_context.get('event_count', 0)}
        - Pattern: {correlation_context.get('attack_pattern', 'Unknown')}
        """
        return base_prompt + correlation_info
    
    return base_prompt

# API Endpoints
@app.get("/")
async def root():
    """Health check"""
    return {"status": "RAG Server Running", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health endpoint used by the backend and frontend model checks."""
    return {
        "status": "healthy",
        "service": "rag_server",
        "llm_model": RAG_LLM_MODEL,
        "investigation_model": RAG_INVESTIGATION_MODEL,
        "embedding_backend": RAG_EMBEDDING_BACKEND,
        "embedding_model": RAG_EMBEDDING_MODEL,
        "ollama_base_url": OLLAMA_BASE_URL,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


@app.get("/models")
async def models():
    """Expose local Ollama model inventory plus active RAG routing config."""
    available_models = get_ollama_models()
    return {
        "status": "success",
        "active": {
            "llm_model": RAG_LLM_MODEL,
            "investigation_model": RAG_INVESTIGATION_MODEL,
            "embedding_backend": RAG_EMBEDDING_BACKEND,
            "embedding_model": RAG_EMBEDDING_MODEL,
            "ollama_base_url": OLLAMA_BASE_URL,
        },
        "available_models": [
            {
                "name": model.get("name"),
                "size": model.get("size"),
                "modified_at": model.get("modified_at"),
                "details": model.get("details", {}),
            }
            for model in available_models
        ],
    }

@app.post("/ingest", response_model=IngestResponse)
async def ingest_data(hours: int = 24):
    """
    Ingest Wazuh alerts into ChromaDB vector store.
    Uses IngestionService (Elasticsearch) for reliable, fast data access.
    Also ingests existing incidents from PostgreSQL.
    """
    try:
        all_documents = []

        # ── Step 1: Fetch alerts via IngestionService (Elasticsearch) ────
        alerts = []
        if unified_alert_service:
            try:
                from services.ingestion_service import IngestionService
                raw = IngestionService().fetch_alerts_optimized(hours=hours, limit=200)
                alerts = raw
                logger.info(f"Fetched {len(alerts)} alerts from Elasticsearch")
            except Exception as e:
                logger.warning(f"IngestionService failed, trying Wazuh REST: {e}")
                alerts = fetch_wazuh_alerts(hours)
        else:
            alerts = fetch_wazuh_alerts(hours)

        # ── Step 2: Create documents from alerts ─────────────────────────
        logger.info(f"Alerts type: {type(alerts)}, length: {len(alerts) if alerts else 0}")
        if alerts and len(alerts) > 0:
            logger.info(f"First alert type: {type(alerts[0])}")
            logger.info(f"First alert sample: {str(alerts[0])[:200]}")
        
        alert_docs = []
        for i, alert in enumerate(alerts[:100]):
            try:
                if isinstance(alert, dict):
                    doc = create_document_from_alert(alert)
                    alert_docs.append(doc)
                else:
                    logger.warning(f"Skipping non-dict alert at index {i}: {type(alert)} - {str(alert)[:100]}")
            except Exception as e:
                logger.warning(f"Error creating document from alert at index {i}: {e}")
        
        all_documents.extend(alert_docs)
        logger.info(f"Created {len(alert_docs)} alert documents")

        # ── Step 3: Fetch incidents from PostgreSQL and add to RAG ────────
        incidents_added = 0
        if incident_manager:
            try:
                from database.db_config import SessionLocal
                from database.models import Incident
                from datetime import datetime, timedelta
                db = SessionLocal()
                since = datetime.utcnow() - timedelta(hours=hours)
                db_incidents = db.query(Incident).filter(
                    Incident.created_at >= since
                ).order_by(Incident.created_at.desc()).limit(50).all()
                db.close()

                for inc in db_incidents:
                    inc_dict = {
                        'id': inc.incident_id,
                        'attack_type': inc.attack_type,
                        'confidence_score': inc.confidence_score,
                        'risk_score': inc.risk_score,
                        'description': inc.description or inc.title,
                        'mitre_techniques': inc.mitre_techniques or [],
                        'created_at': inc.created_at.isoformat() if inc.created_at else None,
                        'source_ips': [],
                        'target_hosts': [],
                        'timeline': []
                    }
                    all_documents.append(create_document_from_incident(inc_dict))
                    incidents_added += 1
                logger.info(f"Added {incidents_added} incidents to RAG")
            except Exception as e:
                logger.warning(f"Could not fetch incidents for RAG: {e}")

        # ── Step 4: Filter metadata and add all documents to ChromaDB ────────────────────────
        if all_documents:
            from langchain_community.vectorstores.utils import filter_complex_metadata
            
            # ✅ FIX: Convert strings to Document objects
            converted_documents = []
            for doc in all_documents:
                if isinstance(doc, str):
                    # Convert string to Document object
                    from langchain.schema import Document
                    converted_documents.append(Document(page_content=doc, metadata={"source": "converted_string"}))
                else:
                    converted_documents.append(doc)
            
            # Filter complex metadata and ensure no None values
            filtered_documents = []
            skipped_count = 0
            for doc in converted_documents:
                try:
                    # Make sure we're working with a Document object
                    if hasattr(doc, 'metadata') and hasattr(doc, 'page_content'):
                        # 🔍 CRITICAL FIX: Check if metadata is valid before filtering
                        if doc.metadata is None:
                            doc.metadata = {}
                        
                        # 🔍 CRITICAL FIX: Skip the problematic filter_complex_metadata function
                        # and implement our own safe filtering
                        try:
                            from langchain.schema import Document
                        except ImportError:
                            from langchain_core.documents import Document
                        
                        # Safe metadata filtering (avoiding LangChain bug)
                        filtered_metadata = {}
                        if isinstance(doc.metadata, dict):
                            for key, value in doc.metadata.items():
                                # Skip complex types that cause issues
                                if isinstance(value, (str, int, float, bool)):
                                    filtered_metadata[key] = value
                                elif isinstance(value, (list, dict)):
                                    # Convert complex types to strings
                                    filtered_metadata[key] = str(value)
                                elif value is None:
                                    # Skip None values
                                    continue
                                else:
                                    # Convert other types to strings
                                    filtered_metadata[key] = str(value)
                        else:
                            # If metadata is not a dict, create empty metadata
                            filtered_metadata = {"source": "fixed_metadata"}
                        
                        # Additional filtering to ensure no None values
                        clean_metadata = {}
                        for key, value in filtered_metadata.items():
                            if value is not None:
                                # Convert complex types to strings if needed
                                if isinstance(value, (list, dict)):
                                    clean_metadata[key] = str(value)
                                else:
                                    clean_metadata[key] = value
                            else:
                                clean_metadata[key] = "" if isinstance(value, str) else 0
                        
                        filtered_documents.append(Document(page_content=doc.page_content, metadata=clean_metadata))
                    else:
                        # If doc is a string or doesn't have required attributes, skip it
                        skipped_count += 1
                        continue
                except Exception as e:
                    # Skip this document if metadata filtering fails
                    skipped_count += 1
                    continue
            
            if skipped_count > 0:
                logger.info(f"Skipped {skipped_count} documents with invalid metadata")
            
            if filtered_documents:
                # Add documents to ChromaDB
                vector_db.add_texts([doc.page_content for doc in filtered_documents], metadatas=[doc.metadata for doc in filtered_documents])
                logger.info(f"Added {len(filtered_documents)} documents to ChromaDB")
            else:
                logger.warning("No valid documents to add after metadata filtering")

        return IngestResponse(
            status="success",
            alerts_processed=len(alerts),
            incidents_created=incidents_added,
            documents_added=len(all_documents),
            correlation_stats={"incidents_in_rag": incidents_added}
        )

    except Exception as e:
        logger.error(f"Error during ingestion: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask", response_model=QueryResponse)
async def ask_query(request: QueryRequest):
    """Ask questions using RAG with correlation context"""
    try:
        # Step 1: Retrieve relevant documents
        logger.info(f"Searching for relevant documents for query: {request.query}")
        relevant_docs = vector_db.similarity_search(
            request.query,
            k=5,
            filter={"document_type": {"$in": ["incident_analysis", "wazuh_alert"]}}
        )
        
        if not relevant_docs:
            return QueryResponse(
                answer="I couldn't find relevant information in the security database. Please try rephrasing your question or ensure recent alerts have been ingested.",
                sources=[],
                context="No relevant context found.",
                correlation_context=None
            )
        
        # Step 2: Build context
        context = "\n\n".join([doc.page_content for doc in relevant_docs])
        
        # Step 3: Check for correlation context if requested
        correlation_context = None
        if request.use_correlation and incident_manager:
            try:
                from database.db_config import SessionLocal
                from database.models import Incident
                from datetime import datetime, timedelta
                db = SessionLocal()
                since = datetime.utcnow() - timedelta(hours=24)
                recent = db.query(Incident).filter(Incident.created_at >= since).all()
                db.close()
                if recent:
                    correlation_context = {
                        "recent_incidents": len(recent),
                        "attack_patterns": list(set(i.attack_type for i in recent)),
                        "avg_confidence": sum(i.confidence_score for i in recent) / len(recent)
                    }
            except Exception as e:
                logger.warning(f"Could not get correlation context: {e}")
        
        # Step 4: Generate prompt
        prompt = generate_soc_prompt(request.query, context, correlation_context)
        
        # Step 5: Get LLM response
        logger.info("Generating LLM response")
        llm_response = llm(prompt)
        
        # Step 6: Prepare sources
        sources = []
        for doc in relevant_docs:
            sources.append({
                "type": doc.metadata.get("document_type", "unknown"),
                "incident_id": doc.metadata.get("incident_id"),
                "rule_id": doc.metadata.get("rule_id"),
                "attack_type": doc.metadata.get("attack_type"),
                "confidence": doc.metadata.get("confidence_score"),
                "timestamp": doc.metadata.get("timestamp"),
                "relevance_score": 0.8  # Placeholder - could be calculated
            })
        
        return QueryResponse(
            answer=llm_response,
            sources=sources,
            context=context,
            correlation_context=correlation_context
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    """Get RAG system statistics"""
    try:
        collection_stats = vector_db._collection.count()

        recent_count = 0
        if incident_manager:
            try:
                from database.db_config import SessionLocal
                from database.models import Incident
                db = SessionLocal()
                since = datetime.utcnow() - timedelta(hours=24)
                recent_count = db.query(Incident).filter(Incident.created_at >= since).count()
                db.close()
            except Exception:
                pass

        return {
            "vector_database": {"total_documents": collection_stats},
            "recent_activity": {
                "incidents_last_24h": recent_count,
                "last_check": datetime.now().isoformat()
            },
            "active_models": {
                "llm_model": RAG_LLM_MODEL,
                "investigation_model": RAG_INVESTIGATION_MODEL,
                "embedding_backend": RAG_EMBEDDING_BACKEND,
                "embedding_model": RAG_EMBEDDING_MODEL,
            },
            "ollama_model_count": len(get_ollama_models()),
            "system_status": "healthy"
        }
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/clear")
async def clear_database():
    """Clear vector database"""
    try:
        vector_db.delete_collection()
        return {"status": "success", "message": "Vector database cleared"}
    except Exception as e:
        logger.error(f"Error clearing database: {e}")
        raise HTTPException(status_code=500, detail=str(e))

class InvestigateRequest(BaseModel):
    query: str
    alert_context: Optional[Dict[str, Any]] = None
    use_correlation: Optional[bool] = False


@app.post("/investigate")
async def investigate(request: InvestigateRequest):
    """
    AI investigation endpoint called by:
    - incident_api.py (POST /api/incidents/<id>/analyze)
    - Alerts.jsx (bulk investigate)
    Uses RAG context + Ollama to analyze incidents/alerts
    """
    try:
        # Try to get relevant context from vector DB
        context = ""
        sources = []
        try:
            relevant_docs = vector_db.similarity_search(request.query, k=3)
            if relevant_docs:
                context = "\n\n".join([doc.page_content for doc in relevant_docs])
                sources = [{"type": doc.metadata.get("document_type", "unknown"),
                            "incident_id": doc.metadata.get("incident_id")} for doc in relevant_docs]
        except Exception:
            pass  # No context available, proceed without it

        # Build prompt
        alert_ctx = request.alert_context or {}
        prompt = f"""You are a SOC analyst. Analyze the following security incident/alert.

{f"Context from similar past incidents:{chr(10)}{context}{chr(10)}" if context else ""}

Current incident/alert:
{request.query}

{f"Alert details: {alert_ctx}" if alert_ctx else ""}

Provide a concise SOC analyst report:
1. What happened (2-3 sentences)
2. Severity: Critical/High/Medium/Low and why
3. MITRE ATT&CK mapping (technique ID + name)
4. Immediate actions (3-5 bullet points)
5. Risk if not addressed"""

        # Call Ollama
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={"model": RAG_INVESTIGATION_MODEL, "prompt": prompt, "stream": False},
            timeout=120
        )

        if response.status_code == 200:
            answer = response.json().get('response', 'No response from AI')
        else:
            answer = f"Ollama returned status {response.status_code}. Ensure Ollama is running with: ollama serve"

        return {"answer": answer, "sources": sources, "context": context[:500] if context else ""}

    except requests.exceptions.ConnectionError:
        return {"answer": "Ollama is not running. Start it with: ollama serve", "sources": [], "context": ""}
    except Exception as e:
        logger.error(f"Investigation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    
    print("🚀 SOC RAG Server Starting on port 8000...")
    print("Using nomic-embed-text for embeddings + qwen2.5:7b-instruct for analysis...")
    print("🔗 Endpoints: /investigate, /ingest, /ask, /stats")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
