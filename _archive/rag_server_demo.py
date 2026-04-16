#!/usr/bin/env python3
"""
RAG Server - Demo Version with Sample Data
For testing without Wazuh API connection
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json
import logging
from datetime import datetime, timedelta

# Import your existing systems (commented out for demo)
# from processors.correlation_engine import CorrelationEngine
# from services.unified_alert_service import unified_alert_service
# from services.incident_manager import IncidentManager

# RAG imports
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.llms import Ollama
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(title="SOC RAG Server - Demo", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://192.168.3.179:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# RAG components
embedding = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    model_kwargs={'device': 'cpu'}
)

# Initialize ChromaDB
vector_db = Chroma(
    persist_directory="./rag_demo_db",
    embedding_function=embedding,
    collection_name="soc_intelligence_demo"
)

# Initialize Ollama LLM
llm = Ollama(
    model="llama3",
    temperature=0.1,
    top_p=0.9,
    repeat_penalty=1.1
)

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

# Helper functions
def load_demo_data():
    """Load demo security data"""
    try:
        with open('demo_alerts.json', 'r') as f:
            alerts = json.load(f)
        
        with open('demo_incidents.json', 'r') as f:
            incidents = json.load(f)
            
        with open('demo_security_data.txt', 'r') as f:
            security_text = f.read()
        
        return alerts, incidents, security_text
    except FileNotFoundError:
        logger.error("Demo data files not found. Run demo_data_setup.py first!")
        return [], [], ""

def create_document_from_incident(incident: Dict[str, Any]) -> Document:
    """Create RAG document from incident"""
    content = f"""
    SOC Incident Analysis
    
    Incident ID: {incident.get('id', 'Unknown')}
    Attack Type: {incident.get('attack_type', 'Unknown')}
    Confidence Score: {incident.get('confidence_score', 0)}%
    Risk Score: {incident.get('risk_score', 0)}
    
    Entities Involved:
    - Source IPs: {incident.get('source_ips', [])}
    - Target Hosts: {incident.get('target_hosts', [])}
    
    Timeline Events: {len(incident.get('timeline', []))}
    MITRE Techniques: {incident.get('mitre_techniques', [])}
    Attack Pattern: {incident.get('attack_pattern', 'Unknown')}
    
    Analysis:
    This incident represents a {incident.get('attack_type', 'unknown')} security event 
    with {incident.get('confidence_score', 0)}% confidence and risk score of {incident.get('risk_score', 0)}.
    The incident involves {len(incident.get('timeline', []))} related events and affects 
    {len(incident.get('target_hosts', []))} systems.
    MITRE ATT&CK techniques: {incident.get('mitre_techniques', [])}
    Attack pattern: {incident.get('attack_pattern', 'Unknown')}
    """
    
    metadata = {
        "incident_id": incident.get('id'),
        "attack_type": incident.get('attack_type'),
        "confidence_score": incident.get('confidence_score'),
        "risk_score": incident.get('risk_score'),
        "source_ips": incident.get('source_ips', []),
        "target_hosts": incident.get('target_hosts', []),
        "timeline_events": len(incident.get('timeline', [])),
        "mitre_techniques": incident.get('mitre_techniques', []),
        "attack_pattern": incident.get('attack_pattern'),
        "created_at": incident.get('created_at'),
        "document_type": "incident_analysis"
    }
    
    return Document(page_content=content, metadata=metadata)

def create_document_from_alert(alert: Dict[str, Any]) -> Document:
    """Create RAG document from alert"""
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
    
    metadata = {
        "alert_id": alert.get('id'),
        "rule_id": alert.get('rule', {}).get('id'),
        "level": alert.get('rule', {}).get('level'),
        "agent_name": alert.get('agent', {}).get('name'),
        "timestamp": alert.get('timestamp'),
        "document_type": "wazuh_alert"
    }
    
    return Document(page_content=content, metadata=metadata)

def generate_soc_prompt(query: str, context: str, correlation_context: Optional[Dict] = None) -> str:
    """Generate SOC-specific prompt"""
    base_prompt = f"""
    You are an expert SOC (Security Operations Center) analyst with deep knowledge of:
    - Wazuh security monitoring
    - MITRE ATT&CK framework
    - Incident response procedures
    - Threat hunting techniques
    - Security correlation analysis
    
    CONTEXT FROM SECURITY DATABASE:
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
        
        CORRELATION INSIGHTS:
        - Attack Type: {correlation_context.get('attack_type', 'Unknown')}
        - Confidence: {correlation_context.get('confidence_score', 0)}%
        - Risk Score: {correlation_context.get('risk_score', 0)}
        """
        return base_prompt + correlation_info
    
    return base_prompt

# API Endpoints
@app.get("/")
async def root():
    """Health check"""
    return {"status": "RAG Server Running - Demo", "version": "1.0.0"}

@app.post("/ingest", response_model=IngestResponse)
async def ingest_data(hours: int = 24):
    """Ingest demo data"""
    try:
        # Load demo data
        alerts, incidents, security_text = load_demo_data()
        
        if not alerts:
            raise HTTPException(status_code=400, detail="Demo data not found. Run demo_data_setup.py first!")
        
        # Create documents from incidents
        documents = [create_document_from_incident(incident) for incident in incidents]
        
        # Add security text as a document
        if security_text:
            documents.append(Document(
                page_content=security_text,
                metadata={"document_type": "security_summary", "created_at": datetime.now().isoformat()}
            ))
        
        # Split documents for better retrieval
        texts = [doc.page_content for doc in documents]
        metadatas = [doc.metadata for doc in documents]
        
        # Add to vector database
        if texts:
            vector_db.add_texts(texts, metadatas=metadatas)
        
        return IngestResponse(
            status="success",
            alerts_processed=len(alerts),
            incidents_created=len(incidents),
            documents_added=len(documents),
            correlation_stats={
                "demo_mode": True,
                "attack_patterns": 2,
                "custom_rules": 0,
                "supported_attack_types": ["ssh_brute_force", "web_attack"]
            }
        )
        
    except Exception as e:
        logger.error(f"Error during ingestion: {e}")
        logger.error(f"Exception type: {type(e)}")
        logger.error(f"Exception args: {e.args}")
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

@app.post("/ask", response_model=QueryResponse)
async def ask_query(request: QueryRequest):
    """Ask questions using RAG"""
    try:
        # Retrieve relevant documents
        logger.info(f"Searching for relevant documents for query: {request.query}")
        relevant_docs = vector_db.similarity_search(
            request.query,
            k=5,
            filter={"document_type": {"$in": ["incident_analysis", "wazuh_alert", "security_summary"]}}
        )
        
        if not relevant_docs:
            return QueryResponse(
                answer="I couldn't find relevant information in the security database. Please try rephrasing your question or ensure demo data has been ingested.",
                sources=[],
                context="No relevant context found.",
                correlation_context=None
            )
        
        # Build context
        context = "\n\n".join([doc.page_content for doc in relevant_docs])
        
        # Check for correlation context
        correlation_context = None
        if request.use_correlation:
            # Look for incident documents
            incident_docs = [doc for doc in relevant_docs if doc.metadata.get("document_type") == "incident_analysis"]
            if incident_docs:
                correlation_context = {
                    "recent_incidents": len(incident_docs),
                    "attack_patterns": list(set(doc.metadata.get("attack_type", "unknown") for doc in incident_docs)),
                    "avg_confidence": sum(doc.metadata.get("confidence_score", 0) for doc in incident_docs) / len(incident_docs)
                }
        
        # Generate prompt
        prompt = generate_soc_prompt(request.query, context, correlation_context)
        
        # Get LLM response
        logger.info("Generating LLM response")
        llm_response = llm(prompt)
        
        # Prepare sources
        sources = []
        for doc in relevant_docs:
            sources.append({
                "type": doc.metadata.get("document_type", "unknown"),
                "incident_id": doc.metadata.get("incident_id"),
                "rule_id": doc.metadata.get("rule_id"),
                "attack_type": doc.metadata.get("attack_type"),
                "confidence": doc.metadata.get("confidence_score"),
                "timestamp": doc.metadata.get("timestamp"),
                "relevance_score": 0.8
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
        # Vector DB stats
        collection_stats = vector_db._collection.count()
        
        return {
            "vector_database": {
                "total_documents": collection_stats,
                "document_types": ["incident_analysis", "wazuh_alert", "security_summary"]
            },
            "correlation_engine": {
                "demo_mode": True,
                "attack_patterns": 2,
                "custom_rules": 0,
                "supported_attack_types": ["ssh_brute_force", "web_attack"]
            },
            "recent_activity": {
                "incidents_last_24h": 2,
                "last_ingestion": datetime.now().isoformat()
            },
            "system_status": "healthy"
        }
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/clear")
async def clear_database():
    """Clear vector database (for testing/reset)"""
    try:
        vector_db.delete_collection()
        vector_db = Chroma(
            persist_directory="./rag_demo_db",
            embedding_function=embedding,
            collection_name="soc_intelligence_demo"
        )
        return {"status": "success", "message": "Vector database cleared"}
    except Exception as e:
        logger.error(f"Error clearing database: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 SOC RAG Server Starting (Demo Mode)...")
    print("📊 Using demo security data...")
    print("🧠 Using ChromaDB for vector storage...")
    print("🤖 Using Ollama LLM...")
    print("🔗 Ready to ingest demo data and provide intelligence...")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,  # Use different port to avoid conflict
        log_level="info"
    )
