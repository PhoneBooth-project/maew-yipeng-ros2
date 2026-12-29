import json
from pathlib import Path
for layout in ('slam', 'nav'):                          # the two layouts of the viewer in view/
    panels = json.loads(Path(f'view/{layout}.json').read_text())['configById']
    big = next(v for k, v in panels.items() if k.startswith('3D!'))      # the large picture
    print(f'view/{layout}.json')
    for topic, how in big['topics'].items():
        if how.get('visible') and 'gradient' in how:
            print(f"    {topic:<28} {how['gradient'][0][:7]}")
        elif how.get('visible') and 'flatColor' in how:
            print(f"    {topic:<28} {how['flatColor'][:7]}")
