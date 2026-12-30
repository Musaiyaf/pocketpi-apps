#!/usr/bin/env python3
"""Rebuild the PocketPi native and Runtime 1 app catalog after updating packages."""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DESC={'converter':'Length, mass, temperature, time and speed','dictionary':'Offline computing glossary','tasks':'Create, complete and organize local tasks','reader':'Read PDF and plain text documents offline'}
def metadata(path):
 raw=path.read_bytes()
 return {'path':path.relative_to(ROOT).as_posix(),'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
latest={}
for path in sorted((ROOT/'packages').glob('*.ppapp')):
 match=re.fullmatch(r'([a-z][a-z0-9-]{1,30})-v([0-9]+)\.ppapp',path.name)
 if not match:raise ValueError('Invalid package filename: '+path.name)
 key,version=match.group(1),int(match.group(2));value=json.loads(path.read_bytes())
 if value.get('id')!=key or value.get('version')!=version or not 1<=version<=100000:raise ValueError('Invalid package identity: '+path.name)
 if path.stat().st_size>512*1024:raise ValueError('Package is too large: '+path.name)
 if key not in DESC and (value.get('kind')!='runtime1' or not isinstance(value.get('name'),str) or not 1<=len(value['name'].strip())<=32 or not isinstance(value.get('description'),str) or len(value['description'])>180 or not isinstance(value.get('script'),str) or not 1<=len(value['script'].encode())<=16384):raise ValueError('Invalid runtime package: '+path.name)
 if key not in latest or version>latest[key][0]:latest[key]=(version,path,value)
apps=[]
for key in list(DESC)+sorted(set(latest)-set(DESC)):
 if key not in latest:continue
 version,path,value=latest[key];entry={'id':key,'version':version,'description':DESC.get(key,value.get('description','')),'package':metadata(path)}
 if key not in DESC:entry.update(runtime=1,name=value['name'].strip())
 screenshot=ROOT/'screenshots'/(key+'.png')
 if screenshot.exists():
  if screenshot.stat().st_size>160*1024:raise ValueError('Screenshot is too large')
  entry['screenshot']=metadata(screenshot)
 apps.append(entry)
if len(apps)>32:raise ValueError('Catalog limit: 32 apps')
(ROOT/'catalog.json').write_text(json.dumps({'format':'PocketPi catalog 1','apps':apps},indent=2)+'\n')
print('Catalog updated:',len(apps),'apps')
