"""Run with PYTHONPATH=python:validation/reference after the release build."""
from pathlib import Path
import json
from html.parser import HTMLParser
import statistics
import sys
sys.path[:0]=['examples', 'validation']
from flow import generate
import water
import steps
from compare import trial

class Check(HTMLParser):
    def __init__(self,page):
        super().__init__()
        self.ids=set()
        self.links=[]
        self.feed(page.read_text())

    def handle_starttag(self, tag, attrs):
        for key, url in attrs:
            if key=="id":
                assert url not in self.ids, url
                self.ids.add(url)
            if key in ('href','src','poster') and not url.startswith('https://'):
                self.links.append(url)

pages={page:Check(page) for page in Path('docs').glob('*.html')}
for page, info in pages.items():
    for url in info.links:
        target,_,fragment=url.partition('#')
        dest=page.parent/target if target else page
        assert dest.is_file(),url
        if fragment:
            assert fragment in pages[dest].ids,url
assert Path('docs/.nojekyll').exists()
for name in ('results.json','paired.json'):
    assert (Path('docs')/name).read_bytes()==(Path('validation')/name).read_bytes()
home=Path('docs/index.html').read_text()
for result in json.loads(Path('docs/paired.json').read_text())['runs']:
    assert format(result['detections'],',') in home
    for engine, samples in result['seconds'].items():
        assert len(samples)==7
        median=statistics.median(samples)*1000
        assert abs(median-result['median_ms'][engine])<1e-6
        assert f'{median:,.2f} ms' in home
assert json.loads(Path('docs/flow.js').read_text().strip()[11:-1])==generate()
data=water.pd.read_csv(water.TABLE)
assert data.groupby("frame").size().tolist()==[465,460]
frames=[part[['y','x']].to_numpy() for _,part in data.groupby('frame')]
for radius,expected in zip((2,4,8),[(442,.487),(447,.491),(447,.491)]):
    n,step=water.measure(data,radius)
    assert (n,round(step,3))==expected
    trial(frames,float(radius),0,'lsa',0)
    print(radius,n,step)
runs = steps.compare()
assert json.loads(steps.DEST.read_text().strip().split("=",1)[1].rstrip(";")) == runs
assert round(100*(runs[1]["msd"]/runs[0]["msd"]-1)) == 25
assert all(sum(run["bins"]) == run["count"] for run in runs)
transcript = Path("tools/film/narration.txt").read_text().strip().split("\n\n")
speech = Path("docs/narration.js").read_text().split("const sentences=",1)[1].split("];",1)[0]
assert json.loads(speech + "]") == transcript
assert all("<p>" + line.replace("Track pie", "Trackpy") + "</p>" in home for line in transcript)
scope={}
for cell in json.loads(Path('examples/first-tracks.ipynb').read_text())['cells']:
    if cell['cell_type']=='code':exec(''.join(cell['source']),scope)
print("Page links, timings, simulation, microscopy and notebook passed.")
