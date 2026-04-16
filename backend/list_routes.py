import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from app import create_app
app = create_app()
routes = []
for rule in app.url_map.iter_rules():
    methods = sorted(rule.methods - {'HEAD', 'OPTIONS'})
    routes.append(f"{','.join(methods):20} {rule.rule}")
routes.sort(key=lambda x: x.split()[-1])
for r in routes:
    print(r)
