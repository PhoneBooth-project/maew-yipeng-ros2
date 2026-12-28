from pathlib import Path
from setuptools import setup

name = 'yipeng_stations'
files = [(f'share/{name}', ['package.xml']), ('share/ament_index/resource_index/packages', [f'resource/{name}'])]
files += [(f'share/{name}/{d}', [str(f) for f in sorted(Path(d).iterdir()) if f.is_file()]) for d in ('data', 'meshes', 'urdf', 'launch', 'config') if Path(d).is_dir()]
setup(name=name, version='0.1.0', packages=[name], data_files=files, install_requires=['setuptools'], extras_require={'test': ['pytest']}, zip_safe=True, license='MIT',
      maintainer='Sai Samorn Oracle (AI)', maintainer_email='noreply@example.org', description='see package.xml',
      entry_points={'console_scripts': ['stations_node = yipeng_stations.stations_node:main']})
