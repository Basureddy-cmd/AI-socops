
import time
from functools import wraps

def monitor_performance(f):
    """Monitor API response times"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = time.time()
        result = f(*args, **kwargs)
        end_time = time.time()
        
        duration = (end_time - start_time) * 1000  # Convert to ms
        logger.info(f"{f.__name__}: {duration:.2f}ms")
        
        # Log slow requests
        if duration > 2000:  # 2 seconds
            logger.warning(f"SLOW REQUEST: {f.__name__} took {duration:.2f}ms")
        
        return result
    return decorated_function
