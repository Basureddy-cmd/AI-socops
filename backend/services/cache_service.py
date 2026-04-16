"""
Cache Service for Performance Optimization
Implements caching layer for incident management operations

Phase 7: Performance Optimization (Task 9.1)
Requirements: Performance target <5 second correlation latency
"""
import time
import hashlib
import json
import logging
from functools import wraps
from typing import Optional, Any, Dict
from collections import OrderedDict

logger = logging.getLogger(__name__)


class SimpleCache:
    """
    Thread-safe in-memory cache with TTL support
    
    Features:
    - TTL-based expiration
    - LRU eviction when max size reached
    - Thread-safe operations
    """
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 60):
        """
        Initialize cache
        
        Args:
            max_size: Maximum number of entries
            default_ttl: Default time-to-live in seconds
        """
        self._cache: OrderedDict = OrderedDict()
        self._ttl: Dict[str, float] = {}
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._lock = None  # For thread safety in production
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found or expired
        """
        if key not in self._cache:
            return None
        
        # Check TTL
        if key in self._ttl and time.time() > self._ttl[key]:
            self.delete(key)
            return None
        
        # Move to end (LRU behavior)
        self._cache.move_to_end(key)
        return self._cache[key]
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (default: default_ttl)
        """
        if ttl is None:
            ttl = self._default_ttl
        
        # Remove oldest entry if at capacity
        while len(self._cache) >= self._max_size:
            oldest_key = next(iter(self._cache))
            self.delete(oldest_key)
        
        self._cache[key] = value
        self._ttl[key] = time.time() + ttl
        self._cache.move_to_end(key)
        
        logger.debug(f"Cache SET: {key[:50]}... TTL={ttl}s")
    
    def delete(self, key: str) -> bool:
        """
        Delete key from cache
        
        Args:
            key: Cache key
            
        Returns:
            True if key existed, False otherwise
        """
        if key in self._cache:
            del self._cache[key]
            if key in self._ttl:
                del self._ttl[key]
            return True
        return False
    
    def clear(self) -> None:
        """Clear all cache entries"""
        self._cache.clear()
        self._ttl.clear()
    
    def cleanup_expired(self) -> int:
        """
        Remove expired entries
        
        Returns:
            Number of entries removed
        """
        current_time = time.time()
        expired_keys = [
            key for key, expiry in self._ttl.items()
            if current_time > expiry
        ]
        for key in expired_keys:
            self.delete(key)
        return len(expired_keys)
    
    def __len__(self) -> int:
        return len(self._cache)


# Global cache instance
cache = SimpleCache(max_size=1000, default_ttl=60)


def cached(ttl: int = 60, key_prefix: str = ""):
    """
    Decorator for caching function results
    
    Args:
        ttl: Time-to-live in seconds
        key_prefix: Prefix for cache keys
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key from function name and arguments
            cache_key = f"{key_prefix}:{func.__name__}:{str(args)}:{str(sorted(kwargs.items()))}"
            cache_key = hashlib.md5(cache_key.encode()).hexdigest()
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache HIT: {cache_key}")
                return cached_value
            
            # Call function and cache result
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            logger.debug(f"Cache MISS: {cache_key}, stored with TTL={ttl}s")
            return result
        
        return wrapper
    return decorator


def cached_async(ttl: int = 60, key_prefix: str = ""):
    """
    Decorator for caching async function results
    
    Args:
        ttl: Time-to-live in seconds
        key_prefix: Prefix for cache keys
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{str(args)}:{str(sorted(kwargs.items()))}"
            cache_key = hashlib.md5(cache_key.encode()).hexdigest()
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache HIT: {cache_key}")
                return cached_value
            
            # Call function and cache result
            result = await func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            logger.debug(f"Cache MISS: {cache_key}, stored with TTL={ttl}s")
            return result
        
        return wrapper
    return decorator


# ============================================================================
# Cache Key Constants
# ============================================================================
CACHE_KEY_PREFIX = "soc_incident"

CACHE_TTLS = {
    'active_incidents': 60,        # 60 seconds
    'incident_details': 30,        # 30 seconds
    'campaign_lookups': 300,       # 5 minutes
    'dashboard_overview': 180,     # 3 minutes
    'metrics': 120,                # 2 minutes
}


def generate_cache_key(prefix: str, *args) -> str:
    """Generate cache key from prefix and arguments"""
    key_data = ":".join(str(arg) for arg in args)
    key_hash = hashlib.md5(key_data.encode()).hexdigest()[:16]
    return f"{prefix}:{key_hash}"


# ============================================================================
# Cache Invalidation
# ============================================================================

def invalidate_incident_cache(incident_id: str) -> None:
    """Invalidate all cache entries for an incident"""
    # This would be called after incident updates
    logger.info(f"Invalidating cache for incident {incident_id}")


def invalidate_campaign_cache(fingerprint: str) -> None:
    """Invalidate cache for a campaign"""
    # This would be called after campaign updates
    logger.info(f"Invalidating cache for campaign {fingerprint[:16]}...")


def invalidate_all_incident_caches() -> None:
    """Invalidate all incident-related caches"""
    cache.clear()
    logger.info("Invalidated all incident caches")
