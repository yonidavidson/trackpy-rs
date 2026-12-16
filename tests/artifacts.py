from pathlib import Path
import json
from html.parser import HTMLParser
import sys
sys.path.insert(0,'examples')
from flow import generate

class Check(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for key, url in attrs:
            if key in ('href','src','poster') and not url.startswith('#'):
                assert url.startswith('./') and (Path('docs')/url.split('#')[0]).is_file(),url
for page in Path('docs').glob('*.html'):
    Check().feed(page.read_text())
assert Path('docs/.nojekyll').exists()
assert Path('docs/results.json').read_bytes()==Path('validation/results.json').read_bytes()
for result in json.loads(Path('docs/results.json').read_text())['runs']:
    for s in [str(result['median_ms']),format(result['detections'],',')]:
        assert s in Path('docs/index.html').read_text()
assert json.loads(Path('docs/flow.js').read_text().strip()[11:-1])==generate()
scope={}
for cell in json.loads(Path('examples/first-tracks.ipynb').read_text())['cells']:
    if cell['cell_type']=='code':exec(''.join(cell['source']),scope)
print("Local page references, published measurements, regenerated trajectories and notebook code passed.")
