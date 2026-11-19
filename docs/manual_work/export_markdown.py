"""Export the illustrated guide to portable Markdown without changing Word files."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import zipfile

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

WORK=Path(__file__).resolve().parent
OUT=WORK.parent
SOURCE=OUT/'Qudo_JSON_工具箱使用教程.docx'
TARGET=OUT/'Qudo_JSON_工具箱使用教程.md'
ASSETS=OUT/'json-workbench-guide-assets'
ASSETS.mkdir(exist_ok=True)
doc=Document(SOURCE)
originals={hashlib.sha256(p.read_bytes()).hexdigest():p
           for p in (WORK/'screenshots').glob('*.png')}
headings=[p.text.strip() for p in doc.paragraphs
          if p.style.name=='Heading 1' and p.text.strip()!='目录']

def slug(text):
    return re.sub(r'[^\w\s-]','',text.lower()).replace(' ','-')

def cell(text):
    return text.replace('|',r'\|').replace('\n','<br>')

blocks=[]
skip_toc=False
images=[]
for item in doc.iter_inner_content():
    if isinstance(item,Table):
        rows=[[c.text.strip() for c in row.cells] for row in item.rows]
        if 'JSONPath' in rows[0]:
            j=rows[0].index('JSONPath')
            for row in rows[1:]:row[j]='`'+row[j]+'`'
        blocks.append('\n'.join([
            '| '+' | '.join(cell(v) for v in rows[0])+' |',
            '| '+' | '.join('---' for _ in rows[0])+' |',
            *['| '+' | '.join(cell(v) for v in row)+' |' for row in rows[1:]]]))
        continue
    text=item.text.strip()
    style=item.style.name
    if style=='Title':
        blocks.append('# '+text.replace('\n',''))
        continue
    if style.startswith('Heading'):
        skip_toc=False
        level=int(style.split()[-1])+1
        blocks.append('#'*level+' '+text)
        if text=='目录':
            blocks.append('\n'.join(f'- [{title}](#{slug(title)})' for title in headings))
            skip_toc=True
        continue
    if skip_toc:
        continue
    for blip in item._p.xpath('.//a:blip'):
        rel=blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
        part=doc.part.related_parts[rel]
        digest=hashlib.sha256(part.blob).hexdigest()
        source=originals.get(digest)
        name=source.name if source else f'screenshot-{len(images)+1:02d}.png'
        destination=ASSETS/name
        destination.write_bytes(part.blob)
        descr=item._p.xpath('.//wp:docPr')
        alt=descr[0].get('descr',name) if descr else name
        link=f'{ASSETS.name}/{name}'
        blocks.append(f'![{alt}]({link})')
        images.append(link)
    if not text:
        continue
    if style=='Caption':
        blocks.append('*'+text+'*')
        continue
    if text.startswith(('{','[')) and '\n' in text:
        json.loads(text)
        blocks.append('```json\n'+text+'\n```')
        continue
    if blocks and re.match(r'^\d+\. ',text) and re.search(r'(^|\n)\d+\. ',blocks[-1]):
        blocks[-1]+='\n'+text
    else:
        blocks.append(text)

content='\n\n'.join(blocks)+'\n'
TARGET.write_text(content,encoding='utf-8')
anchors={slug(h) for h in re.findall(r'^## (.+)$',content,re.M)}
for anchor in re.findall(r'\]\(#([^)]+)\)',content):
    assert anchor in anchors,anchor
for path in images:
    assert (OUT/path).is_file(),path
assert len([h for h in headings if h.startswith('第')])==12
assert len(images)==13
assert content.count('```')==6

archive=OUT/'Qudo_JSON_工具箱使用教程_Markdown图文版.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(TARGET,TARGET.name)
    for path in sorted(set(images)):
        z.write(OUT/path,path)
print(TARGET)
print(archive)
print(f'12 chapters, {len(images)} image placements, {len(set(images))} image files; links and JSON verified.')
