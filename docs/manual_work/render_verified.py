"""Use the skill's PNG renderer with a PDF exported by the local Office renderer."""
from pathlib import Path
import importlib.util
import sys
import os

WORK=Path(__file__).resolve().parent
RUNTIME=Path(r'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1105-1297-0_26.1105.1297.0_x64__3k8sg7r9htsxt\dependencies')
os.environ['PATH']=str(RUNTIME/'native/poppler/Library/bin')+os.pathsep+os.environ['PATH']
skill=Path(r'C:\Users\xueji\.codex\plugins\cache\openai-primary-runtime\documents\26.1105.12137\skills\documents\render_docx.py')
spec=importlib.util.spec_from_file_location('render_docx',skill)
renderer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
legacy='--legacy' in sys.argv
pdf=WORK/('manual_legacy.pdf' if legacy else 'manual_word.pdf')
renderer.convert_to_pdf=lambda *args,**kwargs: (str(pdf),'PDF exported by the local Office document renderer')
source=next(WORK.parent.glob('Qudo_JSON_*.'+('doc' if legacy else 'docx')))
sys.argv=[str(skill),str(source),'--output_dir',str(WORK/('render_legacy' if legacy else 'render')),'--dpi','120']
renderer.main()
