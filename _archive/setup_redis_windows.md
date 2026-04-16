# Redis Setup for Windows

## Quick Setup Options

### Option 1: Docker (Recommended)
If you have Docker installed:

```bash
# Start Redis in Docker
docker run -d --name redis-cache -p 6379:6379 redis:alpine

# Test Redis connection
docker exec -it redis-cache redis-cli ping
# Should return: PONG
```

### Option 2: Windows Subsystem for Linux (WSL)
If you have WSL installed:

```bash
# In WSL terminal
sudo apt update
sudo apt install redis-server

# Start Redis
sudo service redis-server start

# Test connection
redis-cli ping
# Should return: PONG
```

### Option 3: Redis for Windows (Legacy)
Download from: https://github.com/microsoftarchive/redis/releases

1. Download `Redis-x64-3.0.504.msi`
2. Install and start Redis service
3. Test with `redis-cli ping`

### Option 4: Skip Redis (Memory Cache Only)
The system works without Redis using in-memory cache only:
- Caching works but data is lost on restart
- Performance is still good for testing
- Production should use Redis for persistence

## Test Redis Connection

```bash
# Test if Redis is running
redis-cli ping

# Or test from Python
python -c "import redis; r=redis.Redis(); print(r.ping())"
```

## Current Status
Your system is working with **memory cache only**. This is fine for testing, but Redis provides:
- Persistent caching across restarts
- Better performance under load
- Shared cache across multiple processes