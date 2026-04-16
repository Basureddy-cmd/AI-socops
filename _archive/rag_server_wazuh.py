#!/usr/bin/env python3
"""
RAG Server - Integrated with Working Wazuh Client
Uses your existing Wazuh client for real-time data
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json
import logging
from datetime import datetime, timedelta
import sys
import os

# Import your existing systems
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from core.wazuh_client import WazuhClient
from processors.correlation_engine import CorrelationEngine
from services.incident_manager import IncidentManager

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
app = FastAPI(title="SOC RAG Server - Wazuh Integration", version="1.0.0")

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
    persist_directory="./rag_wazuh_db",
    embedding_function=embedding,
    collection_name="soc_intelligence_wazuh"
)

# Initialize Ollama LLM
llm = Ollama(
    model="llama3",
    temperature=0.1,
    top_p=0.9,
    repeat_penalty=1.1
)

# Initialize your existing systems
wazuh_client = WazuhClient()
correlation_engine = CorrelationEngine()
incident_manager = IncidentManager()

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
def create_document_from_wazuh_alert(alert: Dict[str, Any]) -> Document:
    """Create RAG document from Wazuh alert"""
    content = f"""
    Wazuh Security Alert
    
    Rule ID: {alert.get('rule', {}).get('id', 'Unknown')}
    Level: {alert.get('rule', {}).get('level', 'Unknown')}
    Description: {alert.get('rule', {}).get('description', 'No description')}
    
    Agent: {alert.get('agent', {}).get('name', 'Unknown')}
    Timestamp: {alert.get('timestamp', 'Unknown')}
    
    Full Log: {alert.get('full_log', 'No log data')}
    
    Data: {alert.get('data', {})}
    
    Source IP: {alert.get('data', {}).get('srcip', 'Unknown')}
    User: {alert.get('data', {}).get('user', 'Unknown')}
    
    Analysis:
    This Wazuh alert indicates a potential security incident that requires investigation.
    The alert level {alert.get('rule', {}).get('level', 'Unknown')} suggests the severity of the event.
    """
    
    metadata = {
        "alert_id": alert.get('id'),
        "rule_id": alert.get('rule', {}).get('id'),
        "level": alert.get('rule', {}).get('level'),
        "agent_name": alert.get('agent', {}).get('name'),
        "timestamp": alert.get('timestamp'),
        "source_ip": alert.get('data', {}).get('srcip'),
        "user": alert.get('data', {}).get('user'),
        "document_type": "wazuh_alert"
    }
    
    return Document(page_content=content, metadata=metadata)

def create_document_from_incident(incident: Dict[str, Any]) -> Document:
    """Create RAG document from correlated incident"""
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

def generate_soc_prompt(query: str, context: str, correlation_context: Optional[Dict] = None) -> str:
    """Generate SOC-specific prompt"""
    base_prompt = f"""
    You are an expert SOC (Security Operations Center) analyst with deep knowledge of:
    - Wazuh security monitoring
    - MITRE ATT&CK framework
    - Incident response procedures
    - Threat hunting techniques
    - Security correlation analysis
    
    CONTEXT FROM WAZUH ALERTS AND INCIDENTS:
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
    return {"status": "RAG Server Running - Wazuh Integration", "version": "1.0.0"}

@app.post("/ingest", response_model=IngestResponse)
async def ingest_data(hours: int = 24):
    """Ingest Wazuh alerts and correlate them"""
    try:
        # Step 1: Authenticate with Wazuh
        if not wazuh_client.authenticate():
            raise HTTPException(status_code=401, detail="Wazuh authentication failed")
        
        # Step 2: Get Wazuh alerts
        logger.info(f"Fetching Wazuh alerts for last {hours} hours")
        
        # Try different alert endpoints
        alerts = []
        
        # Method 1: Try manager alerts
        try:
            alerts_data = wazuh_client.api_request("/manager/alerts?limit=100")
            if alerts_data and 'data' in alerts_data:
                alerts = alerts_data['data'].get('affected_items', [])
                logger.info(f"Retrieved {len(alerts)} alerts from manager endpoint")
        except Exception as e:
            logger.warning(f"Manager alerts failed: {e}")
        
        # Method 2: Try direct alerts if manager failed
        if not alerts:
            try:
                # Try different alert endpoints
                endpoints = [
                    "/alerts?limit=100",
                    "/alerts?date=now-24h&limit=100",
                    "/manager/alerts?date=now-24h&limit=100"
                ]
                
                for endpoint in endpoints:
                    alerts_data = wazuh_client.api_request(endpoint)
                    if alerts_data and 'data' in alerts_data:
                        alerts = alerts_data['data'].get('affected_items', [])
                        logger.info(f"Retrieved {len(alerts)} alerts from {endpoint}")
                        break
            except Exception as e:
                logger.warning(f"Direct alerts failed: {e}")
        
        if not alerts:
            logger.warning("No alerts retrieved from any Wazuh endpoint")
            raise HTTPException(status_code=404, detail="No alerts found in Wazuh")
        
        # Step 3: Use your correlation engine
        logger.info("Running correlation engine on alerts")
        incidents = correlation_engine.correlate_alerts(alerts)
        
        # Step 4: Store incidents in database
        logger.info(f"Storing {len(incidents)} incidents in database")
        for incident in incidents:
            try:
                incident_manager.create_incident(incident)
            except Exception as e:
                logger.warning(f"Failed to store incident {incident.get('id')}: {e}")
        
        # Step 5: Create RAG documents
        logger.info("Creating RAG documents from incidents and alerts")
        documents = []
        
        # Add incident documents
        for incident in incidents:
            documents.append(create_document_from_incident(incident))
        
        # Add alert documents (sample for context)
        for alert in alerts[:20]:  # Limit to prevent too many documents
            documents.append(create_document_from_wazuh_alert(alert))
        
        # Step 6: Add to vector database
        if documents:
            texts = [doc.page_content for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            
            logger.info(f"Adding {len(documents)} documents to vector database")
            vector_db.add_texts(texts, metadatas=metadatas)
        
        return IngestResponse(
            status="success",
            alerts_processed=len(alerts),
            incidents_created=len(incidents),
            documents_added=len(documents),
            correlation_stats=correlation_engine.get_correlation_stats()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during ingestion: {e}")
        logger.error(f"Exception type: {type(e)}")
        logger.error(f"Exception args: {e.args}")
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

@app.post("/ask", response_model=QueryResponse)
async def ask_query(request: QueryRequest):
    """Ask questions using RAG with Wazuh data"""
    try:
        # Retrieve relevant documents
        logger.info(f"Searching for relevant documents for query: {request.query}")
        relevant_docs = vector_db.similarity_search(
            request.query,
            k=5,
            filter={"document_type": {"$in": ["incident_analysis", "wazuh_alert"]}}
        )
        
        if not relevant_docs:
            return QueryResponse(
                answer="I couldn't find relevant information in the Wazuh security database. Please try rephrasing your question or ensure recent alerts have been ingested.",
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
                "source_ip": doc.metadata.get("source_ip"),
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
        
        # Get recent Wazuh stats
        wazuh_stats = {}
        try:
            if wazuh_client.authenticate():
                manager_info = wazuh_client.api_request("/manager/info")
                if manager_info and 'data' in manager_info:
                    wazuh_stats = manager_info['data']
        except Exception as e:
            logger.warning(f"Failed to get Wazuh stats: {e}")
        
        return {
            "vector_database": {
                "total_documents": collection_stats,
                "document_types": ["incident_analysis", "wazuh_alert"]
            },
            "correlation_engine": correlation_engine.get_correlation_stats(),
            "wazuh_integration": {
                "authenticated": wazuh_client.token is not None,
                "manager_info": wazuh_stats
            },
            "recent_activity": {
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
            persist_directory="./rag_wazuh_db",
            embedding_function=embedding,
            collection_name="soc_intelligence_wazuh"
        )
        return {"status": "success", "message": "Vector database cleared"}
    except Exception as e:
        logger.error(f"Error clearing database: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 SOC RAG Server Starting (Wazuh Integration)...")
    print("📊 Using real Wazuh data...")
    print("🔗 Using correlation engine...")
    print("🧠 Using ChromaDB for vector storage...")
    print("🤖 Using Ollama LLM...")
    print("🔗 Ready to ingest Wazuh alerts and provide intelligence...")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8003,  # Use different port
        log_level="info"
    )
