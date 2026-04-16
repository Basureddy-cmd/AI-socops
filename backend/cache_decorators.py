
# Add to route files for performance optimization
from flask import current_app

def cache_response(timeout=300):
    """Custom cache decorator with conditional caching"""
    def decorator(f):
        def wrapped_function(*args, **kwargs):
            # Don't cache if there are query parameters that might change results
            if kwargs or any(request.args.values()):
                return f(*args, **kwargs)
            
            # Use Flask-Caching
            cache_key = f"{request.endpoint}_{hash(str(sorted(request.args.items())))}"
            cached = current_app.cache.get(cache_key)
            
            if cached is None:
                result = f(*args, **kwargs)
                current_app.cache.set(cache_key, result, timeout=timeout)
                return result
            
            return cached
        return wrapped_function
    return decorator
