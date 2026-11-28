"""Build a static, explicitly labeled sample-data demo for GitHub Pages."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'dist'
OUT.mkdir(exist_ok=True)
for name in ['app.js', 'styles.css']:
    shutil.copyfile(ROOT / 'static' / name, OUT / name)
html = (ROOT / 'static' / 'index.html').read_text()
html = html.replace('<body>', '<body data-demo="true">')
html = html.replace('</header>', '</header><aside class="demo-notice"><strong>Hosted demo — sample data</strong><p>Explore fictional results, filters, and report downloads. This demo does not check websites or upload files. <a href="https://github.com/webidabi-bot/site-monitor#quick-start">Run locally to check your own sites.</a></p></aside>')
(OUT / 'index.html').write_text(html)
shutil.copyfile(ROOT / 'demo' / 'report.json', OUT / 'demo-report.json')
shutil.copyfile(ROOT / 'demo' / 'sites.json', OUT / 'example.json')
(OUT / '.nojekyll').touch()
print('Static sample-data demo built in dist/')
