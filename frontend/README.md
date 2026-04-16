# SOC Intelligence Platform - Frontend

Modern React-based frontend for the SOC Intelligence Platform.

## Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool and dev server
- **React Router** - Client-side routing
- **Tailwind CSS** - Styling
- **Recharts** - Data visualization
- **Axios** - HTTP client
- **Lucide React** - Icons

## Features

### 11 Main Pages

1. **Dashboard** - SOC overview with key metrics and alerts
2. **AI Copilot** - Natural language interface to SOC analytics
3. **Threat Detection** - Real-time threat detection and incidents
4. **Noise Analysis** - Alert noise identification and reduction
5. **ML Suppression** - Intelligent alert suppression recommendations
6. **Forensic Scores** - Asset risk scoring and analysis
7. **MITRE ATT&CK** - Threat detection mapped to MITRE framework
8. **Gap Analysis** - Detection coverage gap identification
9. **Compliance** - PCI DSS, NIST CSF, ISO 27001 tracking
10. **Assets** - Complete asset inventory and monitoring
11. **Security Posture** - Unified security status view

### Key Components

- **Sidebar Navigation** - Easy access to all modules
- **Metric Cards** - Visual KPI displays
- **Interactive Charts** - Line, pie, and bar charts
- **Data Tables** - Sortable and filterable tables
- **Loading States** - Smooth loading experiences
- **Error Handling** - Graceful error management

## Installation

### Prerequisites

- Node.js 16+ and npm
- Backend API running on http://localhost:5000

### Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:3000

### Build for Production

```bash
npm run build
```

Built files will be in the `dist` directory.

### Preview Production Build

```bash
npm run preview
```

## Project Structure

```
frontend/
├── public/              # Static assets
├── src/
│   ├── components/      # Reusable components
│   │   ├── Layout.jsx
│   │   ├── Sidebar.jsx
│   │   ├── Header.jsx
│   │   ├── MetricCard.jsx
│   │   ├── Card.jsx
│   │   ├── Badge.jsx
│   │   └── LoadingSpinner.jsx
│   ├── pages/           # Page components
│   │   ├── Dashboard.jsx
│   │   ├── Copilot.jsx
│   │   ├── ThreatDetection.jsx
│   │   ├── NoiseAnalysis.jsx
│   │   ├── MLSuppression.jsx
│   │   ├── ForensicScores.jsx
│   │   ├── MitreAttack.jsx
│   │   ├── GapAnalysis.jsx
│   │   ├── Compliance.jsx
│   │   ├── Assets.jsx
│   │   └── SecurityPosture.jsx
│   ├── services/        # API services
│   │   └── api.js
│   ├── App.jsx          # Main app component
│   ├── main.jsx         # Entry point
│   └── index.css        # Global styles
├── index.html
├── package.json
├── vite.config.js
├── tailwind.config.js
└── postcss.config.js
```

## API Integration

The frontend connects to the backend API through a proxy configured in `vite.config.js`:

```javascript
proxy: {
  '/api': {
    target: 'http://localhost:5000',
    changeOrigin: true
  }
}
```

All API calls are made through the `src/services/api.js` service layer.

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build

## Environment Variables

Create a `.env` file if you need to customize:

```env
VITE_API_BASE_URL=http://localhost:5000
```

## Styling

The app uses Tailwind CSS with a custom dark theme:

- Primary color: Blue (#3b82f6)
- Background: Dark slate (#0f172a)
- Cards: Dark light (#1e293b)
- Text: Light gray (#f1f5f9)

## Browser Support

- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)

## Development Tips

### Hot Module Replacement

Vite provides instant HMR. Changes to components will reflect immediately without full page reload.

### Component Development

All reusable components are in `src/components/`. Pages use these components for consistency.

### Adding New Pages

1. Create page component in `src/pages/`
2. Add route in `src/App.jsx`
3. Add menu item in `src/components/Sidebar.jsx`
4. Add API function in `src/services/api.js` if needed

### Debugging

- React DevTools browser extension recommended
- Check browser console for errors
- Check Network tab for API call issues

## Performance

- Code splitting by route (automatic with React Router)
- Lazy loading of charts
- Optimized re-renders with React hooks
- Cached API responses (backend caching)

## Troubleshooting

### Port 3000 already in use

```bash
# Kill process on port 3000
npx kill-port 3000

# Or use different port
npm run dev -- --port 3001
```

### API connection errors

1. Verify backend is running on port 5000
2. Check browser console for CORS errors
3. Verify proxy configuration in vite.config.js

### Build errors

```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Styling issues

```bash
# Rebuild Tailwind
npm run build
```

## Future Enhancements

- Real-time updates with WebSockets
- Advanced filtering and search
- Export reports to PDF
- User authentication
- Dark/light theme toggle
- Customizable dashboards
- Alert notifications
- Mobile responsive improvements

## Contributing

1. Follow existing code style
2. Use functional components with hooks
3. Keep components small and focused
4. Add PropTypes or TypeScript for type safety
5. Test on multiple browsers

## License

Part of the SOC Intelligence Platform project.
