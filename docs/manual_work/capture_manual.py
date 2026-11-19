import os
from pathlib import Path
import json
import time
import sys

ROOT = Path(__file__).resolve().parents[2]
WORK = Path(__file__).resolve().parent
SHOTS = WORK / 'screenshots'
SHOTS.mkdir(parents=True, exist_ok=True)
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_SCALE_FACTOR'] = '1.5'
os.environ['JSONWB_HEADLESS'] = '1'
os.environ['JSONWB_DATA_DIR'] = str(WORK/'profile/data')
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QFontDatabase, QFont
from PySide6.QtWidgets import QApplication

app = QApplication([])
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(WORK/'profile/settings'))
for font in ('msyh.ttc', 'consola.ttf', 'arial.ttf', 'msjh.ttc'):
    print('font', font, QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font))
app.setStyle('Fusion')
app.setFont(QFont('Microsoft YaHei', 10))

from app.settings.settings import settings
from app.i18n import set_language
from app.widgets.theme import theme
settings.language = 'zh'
settings.theme = 'light'
settings.font_family = 'Microsoft YaHei'
settings.font_size = 14
settings.indent_choice = '2'
settings.history_store_content = False
set_language('zh')
theme.set_theme('light')
theme.apply()
from app.widgets.mainwindow import MainWindow
from app.modules.settings_dialog import SettingsDialog
from app.utils.worker import shutdown_tasks

DEMO = {
    'project': 'Qudo Demo', 'enabled': True,
    'users': [
        {'id':1001,'name':'Alice','score':95,'active':True,'tags':['developer','admin']},
        {'id':1002,'name':'Bob','score':72,'active':False,'tags':[]}
    ]
}
TEXT = json.dumps(DEMO,ensure_ascii=False,indent=2)
SCHEMA = {
    'type':'object','required':['project','users'],
    'properties':{
        'project':{'type':'string'},
        'users':{'type':'array','items':{
            'type':'object','required':['id','name','score'],
            'properties':{
                'id':{'type':'integer'},'name':{'type':'string','minLength':1},
                'score':{'type':'number','minimum':0,'maximum':100}
            }
        }}
    }
}
(WORK/'demo.json').write_text(TEXT,encoding='utf-8')
(WORK/'schema.json').write_text(json.dumps(SCHEMA,ensure_ascii=False,indent=2),encoding='utf-8')

def pump(seconds=.15):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        app.processEvents()
        time.sleep(.005)

def shot(name, widget):
    if os.environ.get('QUERY_ONLY') and name != '07_jsonpath':
        return
    pump(.2)
    image = widget.grab()
    if name == '04_folding':
        image = image.copy(0, 0, image.width(), min(280, image.height()))
    image.save(str(SHOTS/(name+'.png')))
    print(name, image.width(), image.height(), flush=True)

w=MainWindow()
w.resize(1330,850)
w.show()
w.open_path(str(WORK/'demo.json'))
t=w.workspace.current_tab()
w.workspace.validate_now()
w.workspace.splitter.setSizes([780,340])
pump()
shot('01_main',w)
shot('02_editor',w.workspace)

t.set_text(TEXT.replace('"Qudo Demo",','"Qudo Demo"'))
w.workspace.validate_now()
shot('03_validation',w.workspace)
t.set_text(TEXT)
w.workspace.validate_now()
w.workspace.show_side_tab(0)
users_line=next(i for i,line in enumerate(TEXT.splitlines()) if '"users"' in line)
t.editor.folding.toggle(users_line)
shot('04_folding',t.editor)
t.editor.folding.expand_all()
w.workspace.validate_now()
panel=w.workspace.tree_panel
panel.locate_path(('users',0,'name'))
panel.tree.expandToDepth(2)
shot('05_tree',w.workspace)

w.stack.setCurrentWidget(w.diff_page)
changed=json.loads(TEXT)
changed['users'][1]['score']=82
w.diff_page.set_documents(TEXT,json.dumps(changed,ensure_ascii=False,indent=2))
w.diff_page.run_diff()
shot('06_diff',w.diff_page)

w._show_jsonpath()
w.jsonpath_page.expression_edit.setText('$.users[?(@.score >= 90)].name')
w.jsonpath_page.expression_edit.setMinimumWidth(360)
from PySide6.QtWidgets import QComboBox
for combo in w.jsonpath_page.findChildren(QComboBox):
    combo.setMaximumWidth(180)
w.jsonpath_page.run_query()
shot('07_jsonpath',w.jsonpath_page)

c=w.converter_page
w.stack.setCurrentWidget(c)
c.input_editor.set_text(json.dumps([{'id':u['id'],'name':u['name'],'score':u['score']} for u in DEMO['users']],indent=2))
c.run_conversion()
shot('08_converter',c)

s=w.schema_page
w.stack.setCurrentWidget(s)
s.schema_editor.set_text(json.dumps(SCHEMA,indent=2))
invalid=json.loads(TEXT)
invalid['users'][1]['score']=120
s._instance_value=invalid
s._instance_name='demo.json 分数改为 120'
s._instance_text=json.dumps(invalid)
s._refresh_source_label()
s.run_validation()
shot('09_schema',s)

w._show_stats()
shot('10_statistics',w.stats_page)
w.stack.setCurrentWidget(w.tools_page)
w.tools_page.tabs.setCurrentIndex(1)
w.tools_page.run_empty()
shot('10_empty',w.tools_page)

g=w.generator_page
w.stack.setCurrentWidget(g)
g.count_spin.setValue(3)
g.seed_edit.setText('2026')
g.run_generate()
shot('11_generator',g)

d=SettingsDialog(w)
d.tabs.setCurrentIndex(3)
d.resize(650,530)
d.show()
shot('12_privacy',d)
d.reject()
w.workspace.tabs.setCurrentWidget(t)
t.cancel_validation()
w.close()
shutdown_tasks()
pump()
