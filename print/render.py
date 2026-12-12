# Usage: python render.py <scale> <out.png> [out.pdf]   e.g. python render.py 6 poster.png poster.pdf  (needs: pip install playwright; playwright install chromium)
import sys, pathlib
from playwright.sync_api import sync_playwright
scale=float(sys.argv[1]); out=sys.argv[2]
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={'width':1800,'height':1273},device_scale_factor=scale)
    pg.goto(pathlib.Path(__file__).with_name('poster.html').resolve().as_uri()); pg.wait_for_timeout(500)
    print(pg.evaluate("document.querySelector('.page').scrollHeight"))
    pg.screenshot(path=out,clip={'x':0,'y':0,'width':1800,'height':1273})
    if len(sys.argv)>3: pg.pdf(path=sys.argv[3],width='1800px',height='1273px',print_background=True)
    b.close()
