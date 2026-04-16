# Frontend Setup Guide

## Quick Start (3 Steps)

### Step 1: Install Dependencies

```bash
cd frontend
npm install
```

This will install:
- React 18
- Vite
- Tailwind CSS
- Recharts (charts)
- Axios (API calls)
- React Router
- Lucide React (icons)

### Step 2: Start Backend API

Make sure your Flask backend is running:

```bash
cd backend
python app.py
```

Backend should be running on http://localhost:5000

### Step 3: Start Frontend

```bash
cd frontend
npm run dev
```

Frontend will be available at http://localhost:3000

## What You'll See

### 1. Dashboard (Home Page)
- Total alerts, noise percentage, active threats, active agents
- Alert timeline chart (last 24 hours)
- Top alert rules
- Agent status breakdown
- Recent high-severity alerts table

### 2. AI Copilot
- Chat interface
- Ask questions in natural language
- Get answers with recommendations
- Example questions provided

### 3. Threat Detection
- Active threats with severity badges
- Correlated incidents table
- Affected hosts
- Detection details

### 4. Noise Analysis
- Noise percentage metrics
- Top noisy agents with progress bars
- Noisy rules table
- Actionable vs total alerts

### 5. ML Suppression
- Suppression candidates
- Confidence scores
- Pattern analysis
- Suppress/Ignore actions

### 6. Forensic Scores
- Asset risk scores
- Risk distribution pie chart
- Detailed asset metrics
- Vulnerability counts

### 7. MITRE ATT&CK
- Coverage percentage
- Top detected techniques
- Tactic breakdown
- Technique details

### 8. Gap Analysis
- Total gaps identified
- Critical gaps with recommendations
- Coverage by tactic
- Priority badges

### 9. Compliance
- Overall compliance score
- PCI DSS, NIST CSF, ISO 27001 status
- Missing controls
- Framework progress bars

### 10. Assets
- Total agents count
- OS distribution pie chart
- Agent list with search
- Status indicators

### 11. Security Posture
- Overall risk score (0-100)
- Risk level badge
- Top threats
- Critical assets
- MITRE techniques
- Compliance status
- Recommendations

## Troubleshooting

### npm install fails

```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and try again
rm -rf node_modules package-lock.json
npm install
```

### Port 3000 already in use

```bash
# Windows
netstat -ano | findstr :3000
taskkill /PID <PID> /F

# Or use different port
npm run dev -- --port 3001
```

### Cannot connect to backend

1. Verify backend is running: http://localhost:5000/health
2. Check browser console for errors
3. Verify proxy in vite.config.js

### Blank page or errors

1. Check browser console (F12)
2. Verify all dependencies installed
3. Clear browser cache
4. Restart dev server

### Charts not showing

1. Verify API returns data
2. Check browser console for errors
3. Ensure recharts is installed: `npm install recharts`

## Development Workflow

### Making Changes

1. Edit files in `src/`
2. Changes auto-reload (HMR)
3. Check browser for updates

### Adding New Features

1. Create component in `src/components/` or page in `src/pages/`
2. Import and use in App.jsx
3. Add API calls in `src/services/api.js`
4. Update Sidebar.jsx for navigation

### Styling

Uses Tailwind CSS utility classes:

```jsx
// Example
<div className="bg-dark-light border border-gray-700 rounded-lg p-6">
  <h3 className="text-white font-semibold">Title</h3>
  <p className="text-gray-400">Description</p>
</div>
```

Common classes:
- `bg-dark` - Dark background
- `bg-dark-light` - Lighter dark background
- `text-white` - White text
- `text-gray-400` - Gray text
- `border-gray-700` - Gray border
- `rounded-lg` - Rounded corners
- `p-6` - Padding
- `mb-4` - Margin bottom

## Production Build

### Build

```bash
npm run build
```

Creates optimized build in `dist/` directory.

### Preview

```bash
npm run preview
```

Preview production build locally.

### Deploy

1. Build the app: `npm run build`
2. Copy `dist/` contents to web server
3. Configure web server to serve index.html for all routes
4. Set API_BASE_URL environment variable if needed

### Nginx Example

```nginx
server {
    listen 80;
    server_name your-domain.com;
    root /path/to/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Performance Tips

1. **Backend Caching** - First request is slow (2-5s), subsequent requests are fast (50ms)
2. **Lazy Loading** - Pages load only when accessed
3. **Code Splitting** - Automatic with Vite
4. **Chart Optimization** - Limit data points for large datasets

## Browser DevTools

### React DevTools

Install React DevTools extension:
- Chrome: https://chrome.google.com/webstore
- Firefox: https://addons.mozilla.org/firefox

### Debugging

1. Open DevTools (F12)
2. Check Console for errors
3. Check Network tab for API calls
4. Use React DevTools to inspect components

## Common Issues

### API returns 404

- Backend not running
- Wrong API endpoint
- Check `src/services/api.js`

### API returns 500

- Backend error
- Check Flask logs
- Verify Wazuh connection

### Slow loading

- First request fetches fresh data (normal)
- Subsequent requests use cache (fast)
- Check backend performance

### Charts not rendering

- Data format mismatch
- Check API response structure
- Verify recharts version

## Next Steps

1. Customize colors in `tailwind.config.js`
2. Add more visualizations
3. Implement real-time updates
4. Add user authentication
5. Create custom dashboards
6. Export reports
7. Add notifications

## Support

- Check browser console for errors
- Review backend logs
- Test API endpoints directly
- Verify data format matches expected structure

## File Structure Reference

```
frontend/
├── src/
│   ├── components/          # Reusable UI components
│   │   ├── Layout.jsx       # Main layout wrapper
│   │   ├── Sidebar.jsx      # Navigation sidebar
│   │   ├── Header.jsx       # Top header bar
│   │   ├── MetricCard.jsx   # KPI card component
│   │   ├── Card.jsx         # Generic card wrapper
│   │   ├── Badge.jsx        # Status badge
│   │   └── LoadingSpinner.jsx # Loading indicator
│   ├── pages/               # Page components (11 pages)
│   ├── services/
│   │   └── api.js           # API service layer
│   ├── App.jsx              # Main app with routing
│   ├── main.jsx             # Entry point
│   └── index.css            # Global styles
├── index.html               # HTML template
├── package.json             # Dependencies
├── vite.config.js           # Vite configuration
├── tailwind.config.js       # Tailwind configuration
└── postcss.config.js        # PostCSS configuration
```

## Ready to Start!

```bash
# Terminal 1: Start backend
cd backend
python app.py

# Terminal 2: Start frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 in your browser!
