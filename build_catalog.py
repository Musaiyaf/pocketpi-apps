#!/usr/bin/env python3
"""Rebuild the PocketPi data-only app catalog after updating packages."""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DESC={'converter':'Length, mass, temperature, time and speed','dictionary':'Offline computing glossary','tasks':'Create, complete and organize local tasks','reader':'Read PDF and plain text documents offline'}
def metadata(path):
 raw=path.read_bytes()
 return {'path':path.relative_to(ROOT).as_posix(),'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
latest={}
for path in sorted((ROOT/'packages').glob('*.ppapp')):
 match=re.fullmatch(r'([a-z]+)-v([0-9]+)\.ppapp',path.name)
 if not match:raise ValueError('Invalid package filename: '+path.name)
 key,version=match.group(1),int(match.group(2));value=json.loads(path.read_bytes())
 if key not in DESC or value.get('id')!=key or value.get('version')!=version:raise ValueError('Invalid package identity: '+path.name)
 if path.stat().st_size>512*1024:raise ValueError('Package is too large: '+path.name)
 if key not in latest or version>latest[key][0]:latest[key]=(version,path)
apps=[]
for key in DESC:
 if key not in latest:continue
 version,path=latest[key];entry={'id':key,'version':version,'description':DESC[key],'package':metadata(path)}
 screenshot=ROOT/'screenshots'/(key+'.png')
 if screenshot.exists():
  if screenshot.stat().st_size>160*1024:raise ValueError('Screenshot is too large')
  entry['screenshot']=metadata(screenshot)
 apps.append(entry)
(ROOT/'catalog.json').write_text(json.dumps({'format':'PocketPi catalog 1','apps':apps},indent=2)+'\n')
print('Catalog updated:',len(apps),'apps')
