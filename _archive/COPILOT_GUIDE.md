# SOC AI Copilot - Quick Start Guide

## What is the SOC AI Copilot?

The SOC AI Copilot is a natural language interface to your SOC Intelligence Platform. Instead of checking multiple dashboards, analysts can simply ask questions and get instant answers with actionable recommendations.

## Features

The copilot can answer questions about:

1. **Alert Noise** - "What is our alert noise level?"
2. **Risk Assessment** - "Which hosts are most risky?" or "Why is Fidelis-web-admin risky?"
3. **MITRE ATT&CK** - "What is our MITRE coverage?" or "What attacks are happening?"
4. **Compliance** - "Are we compliant with ISO 27001?"
5. **ML Suppression** - "Which alerts should we suppress?"
6. **Threat Detection** - "What threats are active now?"
7. **Asset Inventory** - "Show me our asset inventory"
8. **Security Posture** - "What is our overall security status?"

## How to Use

### 1. Start the Flask Server

```bash
cd backend
python app.py
```

The server will start on `http://localhost:5000`

### 2. Test the Copilot

#### Quick Test (Single Question)
```bash
python quick_copilot_test.py
```

#### Full Interactive Test (All Question Types)
```bash
python test_copilot.py
```

### 3. Use the API Directly

**Endpoint:** `POST /api/copilot/ask`

**Request:**
```json
{
  "question": "What is our alert noise level?"
}
```

**Response:**
```json
{
  "status": "success",
  "question": "What is our alert noise level?",
  "answer": "**Alert Noise Analysis**\n\nCurrent noise level: **85.5%**\n...",
  "data": { ... },
  "recommendations": [
    {
      "priority": "high",
      "action": "Review and tune noisy agents",
      "impact": "Could reduce noise by 85%"
    }
  ]
}
```

## Example Questions

### Noise Analysis
- "What is our alert noise level?"
- "Why are we getting so many false positives?"
- "Which agents are the noisiest?"

### Risk Assessment
- "Which hosts are most risky?"
- "Why is Fidelis-web-admin risky?"
- "Show me critical assets"
- "What are our top vulnerabilities?"

### MITRE ATT&CK
- "What is our MITRE coverage?"
- "What attack techniques are we seeing?"
- "What are the gaps in our detection?"

### Compliance
- "Are we compliant with ISO 27001?"
- "What is our PCI DSS status?"
- "Show me compliance coverage"

### Threat Detection
- "What attacks are happening now?"
- "What threats are active?"
- "Show me current detections"

### ML Suppression
- "Which alerts should we suppress?"
- "What can we safely ignore?"
- "Show me suppression recommendations"

### Security Overview
- "What is our security posture?"
- "Give me a security status overview"
- "What is our overall risk score?"

## Architecture

The copilot is a **Level 1 Rule-Based System** that:

1. Analyzes your question using keyword matching
2. Routes to the appropriate analytics module
3. Calls internal APIs (noise, MITRE, forensic, etc.)
4. Formats the response in analyst-friendly language
5. Provides actionable recommendations

**No external APIs required** - Everything runs on your existing infrastructure.

## Performance

- First request: 2-5 seconds (fetches fresh data)
- Cached requests: 50-100ms (uses cached analytics)
- Cache timeout: 180-300 seconds depending on endpoint

## Integration

You can integrate the copilot into:

1. **Web Dashboard** - Add a chat interface
2. **Slack/Teams** - Create a bot that calls the API
3. **CLI Tool** - Build a command-line interface
4. **Jupyter Notebooks** - Use for SOC analytics

## Next Steps

### Enhance the Copilot

1. **Add More Question Patterns** - Extend keyword matching
2. **Add LLM Integration** - Connect GPT/Claude for better understanding
3. **Add Context Memory** - Remember previous questions
4. **Add Multi-Step Reasoning** - Chain multiple API calls

### Example: Add LLM Integration

```python
import openai

def ask_with_llm(question, data):
    prompt = f"""
    You are a SOC analyst assistant.
    
    Data: {json.dumps(data)}
    
    Question: {question}
    
    Provide a clear, actionable answer.
    """
    
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}]
    )
    
    return response.choices[0].message.content
```

## Troubleshooting

### Server won't start
- Clear Python cache: `Get-ChildItem -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force`
- Check port 5000 is available
- Verify Wazuh credentials in `secrete.txt file`

### Copilot returns errors
- Check Flask logs for details
- Verify Wazuh API is accessible
- Test individual endpoints first (e.g., `/api/dashboard/overview`)

### Slow responses
- Reduce `hours` parameter (default is 24)
- Check Wazuh/OpenSearch performance
- Review query limits in `ingestion_service.py`

## Support

For issues or questions:
1. Check Flask logs: `backend/app.py` output
2. Test individual APIs: `python test_api.py`
3. Review architecture: `ARCHITECTURE.md`
4. Check optimizations: `PERFORMANCE_OPTIMIZATIONS.md`
