# 🚀 SOC Intelligence Platform - Quick Start

## ✅ What's Ready

Your SOC Intelligence Platform is fully configured with:

- ✅ 12 Core Analytics Modules
- ✅ SOC AI Copilot (Natural Language Interface)
- ✅ Performance Optimizations (2-5s response time)
- ✅ Simple Caching System (50-100x speedup)
- ✅ Wazuh Integration Configured

## 🎯 Start the Platform (3 Steps)

### Step 1: Start the Flask Server
```bash
cd backend
python app.py
```

You should see:
```
SOC Intelligence Platform initialized with simple caching
* Running on http://0.0.0.0:5000
```

### Step 2: Verify Server is Running
Open a new terminal and run:
```bash
python quick_copilot_test.py
```

Expected output:
```
✓ Server is running
✓ Copilot endpoint is working

Question: What is our security posture?

Answer:
SOC Security Posture
Overall Score: 62/100
Risk Level: MEDIUM
...
```

### Step 3: Try the Interactive Copilot
```bash
python test_copilot.py
```

This will walk you through 8 different question types.

## 🤖 Using the Copilot

### Example Questions

**Noise Analysis:**
```bash
curl -X POST http://localhost:5000/api/copilot/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our alert noise level?"}'
```

**Risk Assessment:**
```bash
curl -X POST http://localhost:5000/api/copilot/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Which hosts are most risky?"}'
```

**Security Overview:**
```bash
curl -X POST http://localhost:5000/api/copilot/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our security posture?"}'
```

## 📊 Available APIs

All endpoints are available at `http://localhost:5000`:

| Endpoint | Description |
|----------|-------------|
| `GET /` | Platform info and endpoint list |
| `GET /health` | Health check |
| `POST /api/copilot/ask` | 🤖 Ask questions in natural language |
| `GET /api/dashboard/overview` | SOC overview dashboard |
| `GET /api/noise/analysis` | Alert noise analysis |
| `GET /api/ml/suppression` | ML suppression recommendations |
| `GET /api/forensic/scores` | Asset risk scores |
| `GET /api/mitre/analysis` | MITRE ATT&CK coverage |
| `GET /api/gap/analysis` | Detection gap analysis |
| `GET /api/compliance/analysis` | Compliance status |
| `GET /api/assets/inventory` | Asset inventory |
| `GET /api/security/posture` | Unified security status |

## 📚 Documentation

- **COPILOT_GUIDE.md** - Complete copilot documentation with examples
- **COPILOT_IMPLEMENTATION.md** - Technical implementation details
- **README.md** - Full platform documentation
- **ARCHITECTURE.md** - System architecture
- **PERFORMANCE_OPTIMIZATIONS.md** - Performance tuning details

## 🔧 Troubleshooting

### Server won't start
```bash
# Clear Python cache
Get-ChildItem -Path backend -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force

# Try again
cd backend
python app.py
```

### Port 5000 already in use
```bash
# Find and kill the process using port 5000
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### Wazuh connection errors
Check credentials in `secrete.txt file` and verify:
- Wazuh API: https://103.139.59.211:55000
- OpenSearch: https://103.139.59.211:9200

### Slow responses
- First request: 2-5 seconds (normal - fetching fresh data)
- Subsequent requests: 50-100ms (cached)
- If consistently slow, check Wazuh/OpenSearch performance

## 🎓 Next Steps

### 1. Explore the Copilot
Try different questions:
- "What is our alert noise level?"
- "Which hosts are most risky?"
- "Why is Fidelis-web-admin risky?"
- "What is our MITRE coverage?"
- "Are we compliant with ISO 27001?"
- "Which alerts should we suppress?"
- "What attacks are happening now?"

### 2. Test Individual APIs
```bash
# Run comprehensive API tests
python test_api.py
```

### 3. Build a Dashboard
The copilot API can be integrated into:
- Web dashboard (React, Vue, etc.)
- Slack/Teams bot
- CLI tool
- Jupyter notebooks

### 4. Enhance the Copilot
See `COPILOT_IMPLEMENTATION.md` for ideas:
- Add LLM integration (GPT/Claude)
- Add conversation memory
- Add multi-step reasoning
- Add proactive alerts

## 📈 Performance Expectations

| Metric | Expected Value |
|--------|----------------|
| First API request | 2-5 seconds |
| Cached API request | 50-100ms |
| Copilot response | 2-5 seconds |
| Alert noise reduction | 70-90% |
| Cache hit rate | >80% after warmup |

## 🎉 Success Indicators

Your platform is working correctly if:

- ✅ Server starts without errors
- ✅ `/health` returns `{"status": "healthy"}`
- ✅ Copilot answers questions correctly
- ✅ Recommendations are included in responses
- ✅ Cache logs show "Cache HIT" on repeated requests
- ✅ Response times are under 5 seconds

## 💡 Tips

1. **First Request is Slow** - This is normal. Data is fetched from Wazuh and cached.
2. **Use Caching** - Repeated requests are 50-100x faster due to caching.
3. **Check Logs** - Flask logs show request timing and cache hits/misses.
4. **Start Simple** - Test with copilot first, then explore individual APIs.
5. **Read the Guides** - COPILOT_GUIDE.md has detailed examples.

## 🆘 Need Help?

1. Check Flask server logs for errors
2. Review `COPILOT_GUIDE.md` for examples
3. Test individual APIs with `test_api.py`
4. Verify Wazuh connectivity
5. Clear Python cache and restart

## 🎯 Quick Command Reference

```bash
# Start server
cd backend && python app.py

# Quick test
python quick_copilot_test.py

# Interactive test
python test_copilot.py

# Full API test
python test_api.py

# Clear cache
Get-ChildItem -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force

# Check health
curl http://localhost:5000/health

# Ask copilot
curl -X POST http://localhost:5000/api/copilot/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our security posture?"}'
```

---

**Ready to start?** Run: `cd backend && python app.py`

Then test with: `python quick_copilot_test.py`

🚀 Happy SOC Operations!
