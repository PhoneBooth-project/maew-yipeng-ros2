import xml.etree.ElementTree as ET

def show(node, depth):
    name = node.tag + (f" {node.get('name')}" if node.get('name') else '')
    if node.tag == 'RateController': name += f" hz={node.get('hz')}"
    if node.tag == 'ClearEntireCostmap': return
    print('  ' * depth + name)
    for child in node: show(child, depth + 1)

for f in ('old_plan.xml', 'tuktuk.xml'):
    root = ET.parse(f'/ws/src/yipeng_nav/trees/{f}').getroot()
    print(f'== {f}: how it gets a plan')
    for n in root.iter('RecoveryNode'):
        if n.get('name') == 'ComputePathToPose': show(n, 1)
