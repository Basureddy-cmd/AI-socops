# Time Window Management Implementation

## Overview

Task 1.4 implements configurable time window management for the incident correlation engine. This allows different attack types to have different temporal correlation windows, reflecting their real-world characteristics.

## Requirements Implemented

- **Requirement 1.3**: Alerts occur within a configurable time window
- **Requirement 1.6-1.12**: Default time windows per attack type
- **Requirement 1.13**: Allow configuration of time windows per attack type
- **Requirement 1.14**: Store time window configurations in the database

## Architecture

### Database Schema

**Table: `correlation_time_windows`**
```sql
CREATE TABLE correlation_time_windows (
    id SERIAL PRIMARY KEY,
    attack_type VARCHAR(50) NOT NULL UNIQUE,
    time_window_seconds INTEGER NOT NULL CHECK (time_window_seconds > 0),
    description TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);
```

### Default Time Windows

| Attack Type | Time Window | Rationale |
|-------------|-------------|-----------|
| SSH Brute Force | 10 minutes (600s) | Brute force attacks happen quickly |
| Web Attack | 5 minutes (300s) | Web attacks are rapid and automated |
| Windows Auth Failure | 10 minutes (600s) | Similar to SSH brute force patterns |
| Privilege Escalation | 15 minutes (900s) | Multi-step attacks take longer |
| Malware Detection | 60 minutes (3600s) | Malware campaigns span hours |
| File Integrity | 30 minutes (1800s) | File changes may be gradual |
| Vulnerability Exploit | 20 minutes (1200s) | Exploitation attempts are methodical |

## Implementation Details

### Correlation Engine Enhancements

**1. Database Integration**
- Added PostgreSQL connection for loading/saving time window configurations
- Implemented caching with 5-minute TTL to reduce database queries
- Graceful fallback to defaults if database is unavailable

**2. Configuration Methods**

```python
# Configure time window for an attack type
engine.configure_time_window('ssh_brute_force', 1200)  # 20 minutes

# Get all time window configurations
config = engine.get_time_window_config()
# Returns: {'ssh_brute_force': 1200, 'web_attack': 300, ...}
```

**3. Runtime Updates**
- Time windows can be updated at runtime without restarting the service
- Changes are persisted to the database immediately
- In-memory cache is updated for immediate effect
- Cache automatically refreshes every 5 minutes

**4. Validation**
- Time windows must be positive integers (> 0)
- Invalid values raise `ValueError`
- Database constraints enforce data integrity

### Cache Management

**Cache Strategy:**
- **TTL**: 5 minutes (300 seconds)
- **Invalidation**: Automatic on configuration updates
- **Refresh**: Lazy loading on cache expiration
- **Fallback**: Uses hardcoded defaults if database unavailable

**Benefits:**
- Reduces database load during high-volume correlation
- Ensures consistency across correlation operations
- Allows runtime configuration without service restart

## Usage Examples

### Basic Configuration

```python
from backend.processors.correlation_engine import CorrelationEngine

engine = CorrelationEngine()

# Configure custom time window
engine.configure_time_window('ssh_brute_force', 1800)  # 30 minutes

# Get current configuration
config = engine.get_time_window_config()
print(config['ssh_brute_force'])  # 1800
```

### API Integration (Future)

```python
# REST API endpoint for configuration
@app.put('/api/correlation/time-windows/{attack_type}')
def update_time_window(attack_type: str, seconds: int):
    engine = CorrelationEngine()
    engine.configure_time_window(attack_type, seconds)
    return {'status': 'success', 'attack_type': attack_type, 'time_window_seconds': seconds}

# Get all configurations
@app.get('/api/correlation/time-windows')
def get_time_windows():
    engine = CorrelationEngine()
    return engine.get_time_window_config()
```

### Custom Attack Types

```python
# Configure time window for custom attack type
engine.configure_time_window('custom_ddos_attack', 7200)  # 2 hours

# The engine will now use this window for correlation
alerts = [...]  # Alerts with attack_type='custom_ddos_attack'
incidents = engine.correlate_alerts(alerts)
```

## Database Migration

### Running the Migration

```bash
# Run all pending migrations
python -m backend.database.migrate migrate

# Check migration status
python -m backend.database.migrate status
```

### Migration File

Location: `backend/database/migrations/002_create_time_window_config.sql`

The migration:
1. Creates the `correlation_time_windows` table
2. Inserts default time windows for 7 attack types
3. Creates indexes for performance
4. Sets up automatic timestamp updates

## Testing

### Test Coverage

**Unit Tests**: `backend/processors/test_time_window_management.py`

Tests cover:
- ✅ Default time windows loaded from database
- ✅ Configuration updates persist to database
- ✅ In-memory cache updates on configuration
- ✅ All time windows retrievable via API
- ✅ Validation rejects invalid values
- ✅ Fallback to defaults on database failure
- ✅ Cache TTL refresh mechanism
- ✅ Runtime configuration updates
- ✅ Custom attack type support
- ✅ Database persistence with ON CONFLICT
- ✅ Integration with correlation algorithm

### Running Tests

```bash
# Run all time window tests
python -m pytest backend/processors/test_time_window_management.py -v

# Run specific test
python -m pytest backend/processors/test_time_window_management.py::TestTimeWindowManagement::test_default_time_windows_loaded -v
```

## Performance Considerations

### Database Load
- **Cache TTL**: 5 minutes reduces database queries
- **Batch Loading**: All time windows loaded in single query
- **Indexed Lookups**: `attack_type` column indexed for fast retrieval

### Memory Usage
- **Cache Size**: ~7 entries for default attack types
- **Memory Footprint**: < 1KB for cache
- **No Memory Leaks**: Cache size bounded by attack type count

### Correlation Performance
- **Lookup Time**: O(1) from in-memory cache
- **No Blocking**: Database operations don't block correlation
- **Graceful Degradation**: Falls back to defaults if database slow

## Future Enhancements

### Planned Features
1. **REST API Endpoints**: Full CRUD operations for time windows
2. **UI Configuration**: Frontend interface for time window management
3. **Historical Tracking**: Audit log of time window changes
4. **A/B Testing**: Compare correlation accuracy with different windows
5. **Auto-Tuning**: ML-based optimization of time windows
6. **Per-Source Configuration**: Different windows for different IP ranges

### Monitoring
- Track correlation accuracy by time window
- Alert on configuration changes
- Dashboard showing time window effectiveness

## Troubleshooting

### Database Connection Issues

**Problem**: Engine can't connect to database
```
ERROR - Failed to connect to database: connection refused
```

**Solution**: Engine falls back to hardcoded defaults automatically. Check:
1. PostgreSQL is running
2. Database credentials are correct
3. Network connectivity to database

### Cache Not Updating

**Problem**: Configuration changes not reflected immediately

**Solution**: 
1. Check cache TTL hasn't expired (5 minutes)
2. Verify database update succeeded
3. Force cache refresh by restarting service

### Invalid Time Window

**Problem**: `ValueError: Time window must be positive`

**Solution**: Ensure time window value is > 0 seconds

## References

- **Requirements**: `.kiro/specs/incident-management/requirements.md` (Requirements 1.3, 1.6-1.14)
- **Design**: `.kiro/specs/incident-management/design.md` (Section 1: Correlation Engine)
- **Tasks**: `.kiro/specs/incident-management/tasks.md` (Task 1.4)
- **Database Schema**: `backend/database/migrations/002_create_time_window_config.sql`
- **Implementation**: `backend/processors/correlation_engine.py`
- **Tests**: `backend/processors/test_time_window_management.py`

## Summary

Task 1.4 successfully implements:
- ✅ Database storage for time window configurations
- ✅ Default time windows for 7 attack types
- ✅ Runtime configuration updates
- ✅ In-memory caching with TTL
- ✅ Graceful fallback to defaults
- ✅ Comprehensive test coverage (11/11 tests passing)
- ✅ Database migration script
- ✅ Validation and error handling

The implementation is production-ready and meets all requirements specified in the incident management spec.
