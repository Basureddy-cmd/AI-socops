# Realistic Processing Engines Improvement - Technical Design

## Overview

This design provides **practical, high-impact improvements** to the existing 9 processing engines without over-engineering. The approach builds on the solid Wazuh 4.14.2 foundation and focuses on the **SOC Intelligence Layer** - adding analyst productivity features rather than rebuilding SIEM capabilities.

## Design Philosophy

### What We Keep
- **Existing Architecture**: Python/Flask backend with PostgreSQL
- **Wazuh Integration**: Leverage existing MITRE mapping, vulnerability detection, FIM
- **Current Engines**: Enhance rather than replace existing processors
- **Realistic Performance**: 5K-20K events/second (achievable with current stack)

### What We Improve
- **Alert Enrichment**: Add threat intelligence and asset context
- **False Positive Learning**: Implement analyst feedback learning
- **Correlation**: Add entity relationships and attack progression
- **Risk Scoring**: Multi-factor dynamic scoring
- **Behavioral Detection**: Simple statistical anomaly detection

## Processing Pipeline Design

### Current Pipeline
```
Wazuh Alerts → Log Normalizer → Alert Enrichment → Detection Engine → Correlation Engine → Incident Manager
```

### Enhanced Pipeline
```
Wazuh Alerts → Enhanced Log Normalizer → Intelligent Alert Enrichment → Behavioral Detection → Enhanced Correlation → Improved Forensic Scoring → Incident Manager
                                    ↓
                            Threat Intelligence APIs
                                    ↓
                            Asset Context Service
                                    ↓
                            False Positive Learning
```

## Component Enhancements

### 1. Enhanced Alert Enrichment Engine

**Purpose**: Add threat intelligence, asset context, and improved risk scoring to existing enrichment.

**Current State**: Basic severity mapping and attack classification
**Enhanced State**: Multi-source enrichment with confidence scoring

```python
class EnhancedAlertEnrichment:
    def __init__(self):
        # Keep existing functionality
        self.base_enrichment = AlertEnrichment()
        
        # Add new capabilities
        self.threat_intel = ThreatIntelligenceService()
        self.geo_service = GeoIPService()
        self.dns_service = DNSService()
        self.asset_service = AssetContextService()
        self.risk_calculator = ImprovedRiskCalculator()
        
    def enrich_alert(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced alert enrichment with TI and context"""
        # 1. Apply existing enrichment
        enriched = self.base_enrichment.enrich_alert(alert)
        
        # 2. Add threat intelligence
        ti_data = self._get_threat_intelligence(alert)
        enriched['threat_intelligence'] = ti_data
        
        # 3. Add geolocation context
        geo_data = self._get_geolocation_context(alert)
        enriched['geolocation'] = geo_data
        
        # 4. Add asset context
        asset_context = self._get_asset_context(alert)
        enriched['asset_context'] = asset_context
        
        # 5. Calculate improved risk score
        risk_score = self.risk_calculator.calculate_enhanced_risk(
            enriched, ti_data, asset_context, geo_data
        )
        enriched['enhanced_risk_score'] = risk_score
        
        # 6. Add enrichment metadata
        enriched['enrichment_metadata'] = {
            'enriched_at': datetime.utcnow().isoformat(),
            'enrichment_version': '2.0',
            'confidence_score': self._calculate_enrichment_confidence(ti_data, asset_context),
            'data_sources': self._get_data_sources_used(ti_data, asset_context)
        }
        
        return enriched
```

**Threat Intelligence Integration**:
```python
class ThreatIntelligenceService:
    def __init__(self):
        self.virustotal = VirusTotalAPI(api_key=config.VT_API_KEY)
        self.abuseipdb = AbuseIPDBAPI(api_key=config.ABUSE_API_KEY)
        self.otx = AlienVaultOTXAPI(api_key=config.OTX_API_KEY)
        self.cache = ThreatIntelCache(ttl=14400)  # 4 hours
        
    def get_ip_reputation(self, ip_address: str) -> ThreatIntelData:
        """Get IP reputation from multiple sources"""
        # Check cache first
        cached = self.cache.get(f"ip:{ip_address}")
        if cached:
            return cached
        
        reputation_data = ThreatIntelData(ip=ip_address)
        
        try:
            # VirusTotal (free: 4 requests/minute)
            vt_data = self.virustotal.get_ip_report(ip_address)
            reputation_data.virustotal = self._parse_vt_response(vt_data)
        except Exception as e:
            logger.warning(f"VirusTotal lookup failed for {ip_address}: {e}")
        
        try:
            # AbuseIPDB (free: 1000 requests/day)
            abuse_data = self.abuseipdb.check_ip(ip_address)
            reputation_data.abuseipdb = self._parse_abuse_response(abuse_data)
        except Exception as e:
            logger.warning(f"AbuseIPDB lookup failed for {ip_address}: {e}")
        
        # Calculate overall reputation score
        reputation_data.reputation_score = self._calculate_reputation_score(reputation_data)
        
        # Cache result
        self.cache.set(f"ip:{ip_address}", reputation_data)
        
        return reputation_data
```

**Improved Risk Scoring**:
```python
class ImprovedRiskCalculator:
    """5-factor risk scoring for realistic SOC operations"""
    
    WEIGHTS = {
        'base_severity': 0.40,      # Wazuh rule severity
        'asset_criticality': 0.25,  # Business impact
        'threat_intel': 0.20,       # External reputation
        'geolocation': 0.10,        # Geographic risk
        'time_context': 0.05        # Time-based factors
    }
    
    def calculate_enhanced_risk(self, alert: Dict, ti_data: ThreatIntelData, 
                               asset_context: AssetContext, geo_data: GeoData) -> RiskScore:
        """Calculate realistic 5-factor risk score"""
        
        # Factor 1: Base severity (40%) - from existing Wazuh rule
        base_score = self._score_base_severity(alert.get('rule', {}).get('level', 0))
        
        # Factor 2: Asset criticality (25%) - from Asset Service
        asset_score = self._score_asset_criticality(asset_context.criticality)
        
        # Factor 3: Threat intelligence (20%) - from TI feeds
        ti_score = self._score_threat_intelligence(ti_data)
        
        # Factor 4: Geolocation (10%) - geographic risk
        geo_score = self._score_geolocation_risk(geo_data)
        
        # Factor 5: Time context (5%) - business hours, weekends
        time_score = self._score_time_context(alert.get('timestamp'))
        
        # Calculate weighted total
        total_score = (
            base_score * self.WEIGHTS['base_severity'] +
            asset_score * self.WEIGHTS['asset_criticality'] +
            ti_score * self.WEIGHTS['threat_intel'] +
            geo_score * self.WEIGHTS['geolocation'] +
            time_score * self.WEIGHTS['time_context']
        )
        
        return RiskScore(
            score=int(total_score),
            breakdown={
                'base_severity': {'score': base_score, 'weight': 40},
                'asset_criticality': {'score': asset_score, 'weight': 25},
                'threat_intelligence': {'score': ti_score, 'weight': 20},
                'geolocation': {'score': geo_score, 'weight': 10},
                'time_context': {'score': time_score, 'weight': 5}
            },
            confidence=self._calculate_risk_confidence(ti_data, asset_context)
        )
```

### 2. Improved False Positive Engine

**Purpose**: Learn from analyst feedback to reduce false positives over time.

**Current State**: Basic pattern recognition with hardcoded rules
**Enhanced State**: Machine learning from analyst feedback with confidence-based suppression

```python
class ImprovedFalsePositiveEngine:
    def __init__(self):
        # Keep existing functionality
        self.base_engine = MLSuppressionEngine()
        
        # Add learning capabilities
        self.pattern_learner = PatternLearner()
        self.feedback_collector = FeedbackCollector()
        self.confidence_tracker = ConfidenceTracker()
        self.suppression_db = SuppressionDatabase()
        
    def learn_from_feedback(self, incident_id: str, feedback: str, analyst: str):
        """Learn from analyst feedback on incidents"""
        feedback_data = FeedbackData(
            incident_id=incident_id,
            feedback=feedback,  # 'true_positive', 'false_positive', 'uncertain'
            analyst=analyst,
            timestamp=datetime.utcnow()
        )
        
        # Store feedback
        self.feedback_collector.store_feedback(feedback_data)
        
        # Extract patterns if false positive
        if feedback == 'false_positive':
            incident = self._get_incident_details(incident_id)
            patterns = self.pattern_learner.extract_patterns(incident)
            
            for pattern in patterns:
                self._update_pattern_confidence(pattern, feedback_data)
    
    def _update_pattern_confidence(self, pattern: FPPattern, feedback: FeedbackData):
        """Update pattern confidence based on feedback"""
        existing = self.suppression_db.get_pattern(pattern.signature)
        
        if existing:
            # Update existing pattern
            existing.confirmations += 1
            existing.last_confirmed = datetime.utcnow()
            existing.confidence = self._calculate_pattern_confidence(existing)
            
            # Auto-suppress if confidence > 0.8 and confirmations >= 3
            if existing.confidence > 0.8 and existing.confirmations >= 3:
                existing.auto_suppress = True
                logger.info(f"Pattern {pattern.signature} now auto-suppressed")
        else:
            # Create new pattern
            new_pattern = SuppressionPattern(
                signature=pattern.signature,
                rule_id=pattern.rule_id,
                source_ip=pattern.source_ip,
                target_host=pattern.target_host,
                confirmations=1,
                confidence=0.3,  # Start with low confidence
                created_at=datetime.utcnow(),
                created_by=feedback.analyst,
                auto_suppress=False
            )
            self.suppression_db.store_pattern(new_pattern)
```

**Pattern Learning Algorithm**:
```python
class PatternLearner:
    """Learn suppression patterns from false positive incidents"""
    
    def extract_patterns(self, incident: Incident) -> List[FPPattern]:
        """Extract learnable patterns from false positive incident"""
        patterns = []
        
        for alert in incident.alerts:
            # Pattern 1: Rule + Source IP
            if alert.source_ip:
                patterns.append(FPPattern(
                    signature=f"rule:{alert.rule_id}:srcip:{alert.source_ip}",
                    rule_id=alert.rule_id,
                    source_ip=alert.source_ip,
                    pattern_type='rule_srcip'
                ))
            
            # Pattern 2: Rule + Target Host
            if alert.target_host:
                patterns.append(FPPattern(
                    signature=f"rule:{alert.rule_id}:host:{alert.target_host}",
                    rule_id=alert.rule_id,
                    target_host=alert.target_host,
                    pattern_type='rule_host'
                ))
            
            # Pattern 3: Rule + Time Pattern (for scheduled tasks)
            hour = datetime.fromisoformat(alert.timestamp).hour
            patterns.append(FPPattern(
                signature=f"rule:{alert.rule_id}:hour:{hour}",
                rule_id=alert.rule_id,
                time_pattern=hour,
                pattern_type='rule_time'
            ))
        
        return patterns
```

### 3. Enhanced Correlation Engine

**Purpose**: Add entity relationship tracking and attack progression detection.

**Current State**: Time-window correlation with basic entity matching
**Enhanced State**: Entity relationship tracking with attack progression analysis

```python
class EnhancedCorrelationEngine:
    def __init__(self):
        # Keep existing functionality
        self.base_correlation = CorrelationEngine()
        
        # Add entity tracking
        self.entity_tracker = EntityRelationshipTracker()
        self.attack_progression = AttackProgressionDetector()
        self.campaign_tracker = CampaignTracker()
        
    def correlate_alerts(self, enriched_alerts: List[Dict]) -> List[Dict]:
        """Enhanced correlation with entity relationships"""
        # 1. Apply existing correlation
        base_incidents = self.base_correlation.correlate_alerts(enriched_alerts)
        
        # 2. Track entity relationships
        for alert in enriched_alerts:
            self.entity_tracker.track_relationships(alert)
        
        # 3. Enhance incidents with entity context
        enhanced_incidents = []
        for incident in base_incidents:
            # Add entity relationship context
            entity_context = self.entity_tracker.get_incident_context(incident)
            incident['entity_relationships'] = entity_context
            
            # Detect attack progression
            progression = self.attack_progression.analyze_progression(incident)
            incident['attack_progression'] = progression
            
            # Track campaign relationships
            campaign_info = self.campaign_tracker.analyze_campaign(incident)
            incident['campaign_context'] = campaign_info
            
            enhanced_incidents.append(incident)
        
        return enhanced_incidents
```

**Entity Relationship Tracking**:
```python
class EntityRelationshipTracker:
    """Track relationships between security entities"""
    
    def __init__(self):
        self.relationships_db = EntityRelationshipDB()
        
    def track_relationships(self, alert: Dict):
        """Track entity relationships from alert"""
        timestamp = datetime.fromisoformat(alert['timestamp'])
        
        # User-Host relationships
        if alert.get('user') and alert.get('host'):
            self._track_relationship(
                entity1=f"user:{alert['user']}",
                entity2=f"host:{alert['host']}",
                relationship_type='user_host_access',
                timestamp=timestamp,
                alert_id=alert['event_id']
            )
        
        # Host-IP relationships
        if alert.get('host') and alert.get('source_ip'):
            self._track_relationship(
                entity1=f"host:{alert['host']}",
                entity2=f"ip:{alert['source_ip']}",
                relationship_type='host_ip_communication',
                timestamp=timestamp,
                alert_id=alert['event_id']
            )
        
        # Process-File relationships
        if alert.get('process') and alert.get('file_path'):
            self._track_relationship(
                entity1=f"process:{alert['process']}",
                entity2=f"file:{alert['file_path']}",
                relationship_type='process_file_access',
                timestamp=timestamp,
                alert_id=alert['event_id']
            )
```

### 4. Simple Behavioral Detection

**Purpose**: Add basic behavioral anomaly detection without complex ML.

**Implementation**: Statistical thresholds with 7-day baselines

```python
class SimpleBehavioralDetection:
    """Simple statistical behavioral anomaly detection"""
    
    def __init__(self):
        self.baseline_builder = SimpleBaselineBuilder()
        self.anomaly_detector = StatisticalAnomalyDetector()
        
    def detect_behavioral_anomalies(self, alerts: List[Dict]) -> List[BehavioralAnomaly]:
        """Detect simple behavioral anomalies"""
        anomalies = []
        
        # Group alerts by entity
        user_alerts = self._group_by_user(alerts)
        host_alerts = self._group_by_host(alerts)
        
        # Detect user anomalies
        for user, user_alert_list in user_alerts.items():
            user_anomalies = self._detect_user_anomalies(user, user_alert_list)
            anomalies.extend(user_anomalies)
        
        # Detect host anomalies
        for host, host_alert_list in host_alerts.items():
            host_anomalies = self._detect_host_anomalies(host, host_alert_list)
            anomalies.extend(host_anomalies)
        
        return anomalies
    
    def _detect_user_anomalies(self, user: str, alerts: List[Dict]) -> List[BehavioralAnomaly]:
        """Detect user behavioral anomalies"""
        anomalies = []
        
        # Get user baseline
        baseline = self.baseline_builder.get_user_baseline(user)
        
        # Check login time anomalies
        login_times = [self._extract_hour(alert) for alert in alerts if self._is_login_alert(alert)]
        if login_times:
            unusual_times = self.anomaly_detector.detect_time_anomalies(login_times, baseline.login_hours)
            for time in unusual_times:
                anomalies.append(BehavioralAnomaly(
                    entity=f"user:{user}",
                    anomaly_type='unusual_login_time',
                    description=f"User {user} logged in at unusual time: {time}:00",
                    confidence=0.7,
                    baseline_data=baseline.login_hours
                ))
        
        return anomalies
```

## Performance Architecture

### Realistic Performance Targets
- **Throughput**: 5,000-20,000 events/second
- **Latency**: <2 seconds for full enrichment pipeline
- **Memory**: <4GB per processing node
- **CPU**: <70% utilization under normal load

### Caching Strategy
```python
class EnrichmentCache:
    """Multi-level caching for performance"""
    
    def __init__(self):
        # L1: In-memory cache (1000 items, 5 minutes TTL)
        self.memory_cache = TTLCache(maxsize=1000, ttl=300)
        
        # L2: Redis cache (4 hours TTL)
        self.redis_cache = RedisCache(ttl=14400)
    
    def get_threat_intel(self, key: str) -> Optional[ThreatIntelData]:
        """Get threat intelligence with multi-level caching"""
        # Check L1 cache
        result = self.memory_cache.get(key)
        if result:
            return result
        
        # Check L2 cache
        result = self.redis_cache.get(key)
        if result:
            self.memory_cache[key] = result
            return result
        
        return None
```

## Integration Architecture

### API Rate Limiting
```python
class ThreatIntelRateLimiter:
    """Manage API rate limits for threat intelligence"""
    
    def __init__(self):
        self.vt_limiter = RateLimiter(max_calls=4, period=60)  # 4/minute
        self.abuse_limiter = RateLimiter(max_calls=1000, period=86400)  # 1000/day
        
    def get_ip_reputation(self, ip: str) -> ThreatIntelData:
        """Get IP reputation with rate limiting"""
        # Check cache first
        cached = self.cache.get(f"ip:{ip}")
        if cached:
            return cached
        
        # Rate-limited API calls
        with self.vt_limiter:
            vt_data = self.virustotal_api.get_ip_report(ip)
        
        with self.abuse_limiter:
            abuse_data = self.abuseipdb_api.check_ip(ip)
        
        # Combine and cache result
        result = self._combine_ti_data(vt_data, abuse_data)
        self.cache.set(f"ip:{ip}", result)
        return result
```

## Data Models

### Enhanced Alert Schema
```python
@dataclass
class EnhancedAlert:
    # Original alert data
    event_id: str
    timestamp: datetime
    rule_id: str
    severity: str
    
    # Enhanced enrichment
    threat_intelligence: ThreatIntelData
    geolocation: GeoData
    asset_context: AssetContext
    enhanced_risk_score: RiskScore
    behavioral_context: BehavioralContext
    
    # Metadata
    enrichment_metadata: EnrichmentMetadata
    processing_time: float
    confidence_score: float

@dataclass
class ThreatIntelData:
    ip_reputation: Optional[int] = None
    domain_reputation: Optional[int] = None
    hash_reputation: Optional[int] = None
    threat_categories: List[str] = field(default_factory=list)
    confidence: float = 0.0
    sources: List[str] = field(default_factory=list)
    last_updated: datetime = field(default_factory=datetime.utcnow)
```

This design provides practical, achievable improvements that directly help SOC analysts while respecting your existing Wazuh foundation and realistic performance constraints.