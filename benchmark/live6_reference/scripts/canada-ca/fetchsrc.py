import sys, os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
urls = sys.argv[1:]
with sync_playwright() as p:
    r = p.request.new_context()
    for u in urls:
        resp = r.get(u)
        name = u.split('?')[0].rstrip('/').split('/')[-1] or 'index.html'
        open(os.path.join(HERE, 'source', name), 'wb').write(resp.body())
        print(resp.status, len(resp.body()), name)
