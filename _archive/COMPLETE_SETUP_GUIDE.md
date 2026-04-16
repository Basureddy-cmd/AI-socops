# SOC Intelligence Platform - Complete Setup Guide

## Overview

You now have a complete, production-ready SOC Intelligence Platform with:
- **Backend**: Flask API with 12 analytics modules + AI Copilot
- **Frontend**: Modern React dashboard with 11 pages

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    User Browser                         │
│              http://localhost:3000                      │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              React Frontend (Vite)                      │
│  • 11 Pages (Dashboard, Copilot, Threats, etc.)        │
│  • Tailwind CSS styling                                │
│  • Recharts visualizations                             │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP/REST API
                     ▼
┌─────────────────────────────────────────────────────────┐
│              Flask Backend API                          │
│              http://localhost:5000                      │
│  • 12 Analytics Modules                                │
│  • AI Copilot                                           │
│  • Caching Layer                                        │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│         Wazuh API + OpenSearch                          │
│         https://103.139.59.211                          │
└─────────────────────────────────────────────────────────┘
```

## Complete Installation (5 Minutes)

### Step 1: Backend Setup (2 minutes)

```bash
# Navigate to backend
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Start Flask server
python app.py
```

Expected output:
```
SOC Intelligence Platform initialized with simple caching
* Running on http://0.0.0.0:5000
```

### Step 2: Frontend Setup (3 minutes)

Open a NEW terminal:

```bash
# Navigate to frontend
cd frontend

# Install Node dependencies (first time only)
npm install

# Start development server
npm run dev
```

Expected output:
```
VITE v5.0.8  ready in 1234 ms

➜  Local:   http://localhost:3000/
➜  Network: use --host to expose
```

### Step 3: Access the Platform

Open your browser and go to: **http://localhost:3000**

You should see the SOC Intelligence Platform dashboard!

## What's Included

### Backend (Flask API)

**12 Core Modules:**
1. Data Ingestion Layer
2. Normalization Engine
3. Correlation Engine
4. Detection Engine
5. Noise Reduction Engine
6. ML Suppression Engine
7. Forensic Scoring Engine
8. MITRE ATT&CK Mapping
9. Gap Analysis Engine
10. Compliance Engine
11. Asset Visibility Engine
12. Dashboard & Reporting APIs

**Plus:**
13. SOC AI Copilot (Natural Language Interface)

**API Endpoints:**
- `GET /api/dashboard/overview` - SOC overview
- `GET /api/dashboard/threat-detection` - Threat detection
- `POST /api/copilot/ask` - AI Copilot
- `GET /api/noise/analysis` - Noise analysis
- `GET /api/ml/suppression` - ML suppression
- `GET /api/forensic/scores` - Forensic scores
- `GET /api/mitre/analysis` - MITRE analysis
- `GET /api/gap/analysis` - Gap analysis
- `GET /api/compliance/analysis` - Compliance
- `GET /api/assets/inventory` - Asset inventory
- `GET /api/security/posture` - Security posture

### Frontend (React Dashboard)

**11 Pages:**

1. **Dashboard** - SOC overview with metrics, charts, and alerts
2. **AI Copilot** - Chat interface for natural language queries
3. **Threat Detection** - Active threats and correlated incidents
4. **Noise Analysis** - Alert noise identification and reduction
5. **ML Suppression** - Intelligent suppression recommendations
6. **Forensic Scores** - Asset risk scoring and analysis
7. **MITRE ATT&CK** - Threat detection mapped to MITRE framework
8. **Gap Analysis** - Detection coverage gaps
9. **Compliance** - PCI DSS, NIST CSF, ISO 27001 tracking
10. **Assets** - Complete asset inventory
11. **Security Posture** - Unified security status

**Features:**
- Dark theme optimized for SOC environments
- Interactive charts and visualizations
- Real-time data updates
- Responsive design
- Fast navigation
- Loading states
- Error handling

## Testing the Platform

### 1. Test Backend API

```bash
# Test health endpoint
curl http://localhost:5000/health

# Test dashboard
curl http://localhost:5000/api/dashboard/overview?hours=24

# Test copilot
curl -X POST http://localhost:5000/api/copilot/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our security posture?"}'
```

### 2. Test Frontend

1. Open http://localhost:3000
2. Navigate through all 11 pages using sidebar
3. Try the AI Copilot with example questions
4. Check charts and tables load correctly

### 3. Test Integration

1. Ask copilot: "What is our alert noise level?"
2. Go to Noise Analysis page
3. Verify data matches
4. Check other pages for consistency

## Performance Expectations

| Metric | Expected Value |
|--------|----------------|
| Backend first request | 2-5 seconds |
| Backend cached request | 50-100ms |
| Frontend page load | <1 second |
| Chart rendering | <500ms |
| API response size | 10-500KB |

## File Structure

```
soc-intelligence-platform/
├── backend/                    # Flask API
│   ├── core/
│   │   └── wazuh_client.py
│   ├── services/
│   │   ├── ingestion_service.py
│   │   ├── mitre_service.py
│   │   └── asset_service.py
│   ├── processors/
│   │   ├── log_normalizer.py
│   │   ├── detection_engine.py
│   │   ├── noise_analyzer.py
│   │   ├── ml_suppression_engine.py
│   │   ├── forensic_score_engine.py
│   │   ├── correlation_engine.py
│   │   ├── gap_analyzer.py
│   │   └── compliance_mapper.py
│   ├── routes/
│   │   ├── dashboard_api.py
│   │   ├── copilot_api.py
│   │   ├── noise_api.py
│   │   ├── ml_api.py
│   │   ├── forensic_api.py
│   │   ├── mitre_api.py
│   │   ├── gap_api.py
│   │   ├── compliance_api.py
│   │   ├── asset_api.py
│   │   └── security_posture_api.py
│   ├── app.py
│   └── requirements.txt
│
├── frontend/                   # React Dashboard
│   ├── src/
│   │   ├── components/
│   │   │   ├── Layout.jsx
│   │   │   ├── Sidebar.jsx
│   │   │   ├── Header.jsx
│   │   │   ├── MetricCard.jsx
│   │   │   ├── Card.jsx
│   │   │   ├── Badge.jsx
│   │   │   └── LoadingSpinner.jsx
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Copilot.jsx
│   │   │   ├── ThreatDetection.jsx
│   │   │   ├── NoiseAnalysis.jsx
│   │   │   ├── MLSuppression.jsx
│   │   │   ├── ForensicScores.jsx
│   │   │   ├── MitreAttack.jsx
│   │   │   ├── GapAnalysis.jsx
│   │   │   ├── Compliance.jsx
│   │   │   ├── Assets.jsx
│   │   │   └── SecurityPosture.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── test_api.py                 # API test script
├── test_copilot.py             # Copilot test script
├── quick_copilot_test.py       # Quick copilot test
├── README.md                   # Main documentation
├── FRONTEND_SETUP.md           # Frontend setup guide
├── COPILOT_GUIDE.md            # Copilot documentation
├── START_HERE.md               # Quick start guide
└── COMPLETE_SETUP_GUIDE.md     # This file
```

## Common Tasks

### Start Both Services

```bash
# Terminal 1: Backend
cd backend && python app.py

# Terminal 2: Frontend
cd frontend && npm run dev
```

### Stop Services

- Backend: Press `Ctrl+C` in terminal
- Frontend: Press `Ctrl+C` in terminal

### Restart Services

Just stop and start again. No cleanup needed.

### Clear Cache

Backend cache is in-memory, so restarting clears it.

Frontend:
```bash
# Clear browser cache or hard refresh (Ctrl+Shift+R)
```

### Update Dependencies

Backend:
```bash
cd backend
pip install -r requirements.txt --upgrade
```

Frontend:
```bash
cd frontend
npm update
```

## Troubleshooting

### Backend Issues

**Port 5000 already in use:**
```bash
# Windows
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:5000 | xargs kill -9
```

**Wazuh connection errors:**
- Check credentials in `secrete.txt file`
- Verify Wazuh API is accessible
- Check network connectivity

**Import errors:**
```bash
# Clear Python cache
Get-ChildItem -Path backend -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Frontend Issues

**Port 3000 already in use:**
```bash
# Use different port
npm run dev -- --port 3001
```

**npm install fails:**
```bash
# Clear npm cache
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

**Cannot connect to backend:**
1. Verify backend is running: http://localhost:5000/health
2. Check browser console for errors
3. Verify proxy in vite.config.js

**Blank page:**
1. Check browser console (F12)
2. Verify all dependencies installed
3. Clear browser cache
4. Restart dev server

## Production Deployment

### Backend

```bash
# Use production WSGI server
pip install gunicorn

# Run with gunicorn
cd backend
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Frontend

```bash
# Build for production
cd frontend
npm run build

# Serve with nginx or apache
# Copy dist/ contents to web server
```

## Security Considerations

1. **Change default credentials** in production
2. **Enable HTTPS** for both frontend and backend
3. **Add authentication** for API endpoints
4. **Implement rate limiting** on API
5. **Use environment variables** for sensitive data
6. **Enable CORS** only for trusted origins
7. **Regular security updates** for dependencies

## Performance Optimization

### Backend
- Caching is already implemented (180-300s TTL)
- Query limits prevent large data fetches
- Time-based indices for faster queries

### Frontend
- Code splitting by route (automatic)
- Lazy loading of charts
- Optimized re-renders
- Production build minification

## Monitoring

### Backend Logs
```bash
# View Flask logs
cd backend
python app.py

# Logs show:
# - Request timing
# - Cache hits/misses
# - API errors
```

### Frontend Logs
- Open browser DevTools (F12)
- Check Console tab for errors
- Check Network tab for API calls

## Next Steps

### Immediate
1. ✅ Backend running
2. ✅ Frontend running
3. ✅ Test all pages
4. ✅ Try AI Copilot

### Short Term
1. Customize colors/branding
2. Add user authentication
3. Set up production deployment
4. Configure monitoring/alerting

### Long Term
1. Add real-time updates (WebSockets)
2. Implement custom dashboards
3. Add report export (PDF/CSV)
4. Mobile app development
5. Advanced ML models
6. Integration with other tools

## Support & Documentation

- **Main README**: `README.md`
- **Frontend Setup**: `FRONTEND_SETUP.md`
- **Copilot Guide**: `COPILOT_GUIDE.md`
- **Quick Start**: `START_HERE.md`
- **Architecture**: `ARCHITECTURE.md`
- **Performance**: `PERFORMANCE_OPTIMIZATIONS.md`

## Success Checklist

- [ ] Backend starts without errors
- [ ] Frontend starts without errors
- [ ] Can access http://localhost:3000
- [ ] Dashboard loads with data
- [ ] All 11 pages accessible
- [ ] AI Copilot responds to questions
- [ ] Charts render correctly
- [ ] Tables show data
- [ ] No console errors

## You're All Set!

Your SOC Intelligence Platform is ready to use. Start exploring the dashboard and try asking the AI Copilot questions about your security posture!

**Quick Test:**
1. Open http://localhost:3000
2. Click "AI Copilot" in sidebar
3. Ask: "What is our security posture?"
4. Get instant analysis with recommendations!

Enjoy your new SOC platform! 🚀
