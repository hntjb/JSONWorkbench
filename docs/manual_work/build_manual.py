from pathlib import Path
import json

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

WORK=Path(__file__).resolve().parent
OUT=WORK.parent
SHOTS=WORK/'screenshots'
doc=Document()
sec=doc.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.6)
sec.left_margin=Cm(2);sec.right_margin=Cm(2)
sec.footer_distance=Cm(.7)

for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption']:
    st=doc.styles[name]
    st.font.name='Microsoft YaHei'
    st._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Microsoft YaHei')
    st.font.color.rgb=RGBColor(0,0,0)
    st.paragraph_format.widow_control=True
normal=doc.styles['Normal']
normal.font.size=Pt(10.5)
normal.paragraph_format.line_spacing=1.22
normal.paragraph_format.space_after=Pt(5)
for name,size in [('Title',28),('Subtitle',12),('Heading 1',18),('Heading 2',12),('Heading 3',11)]:
    st=doc.styles[name];st.font.size=Pt(size)
    st.paragraph_format.space_before=Pt(10 if name!='Heading 1' else 0)
    st.paragraph_format.space_after=Pt(7)
    st.paragraph_format.keep_with_next=True
doc.styles['Caption'].font.size=Pt(9)
doc.styles['Caption'].font.color.rgb=RGBColor.from_string('555555')
doc.styles['Caption'].paragraph_format.space_after=Pt(9)
doc.styles['Caption'].paragraph_format.space_before=Pt(3)
doc.styles['Subtitle'].font.italic=False
for border in list(doc.styles.element.xpath('.//w:pBdr')):
    border.getparent().remove(border)

footer=sec.footer.paragraphs[0]
footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Qudo JSON 工具箱使用教程  ·  ').font.size=Pt(8)
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE')
footer._p.append(field)
doc.core_properties.title='Qudo JSON 工具箱使用教程'
doc.core_properties.subject='带界面截图的十二章操作教程'
doc.core_properties.author='Qudo'
doc.core_properties.keywords='JSON JSONPath JSON Schema 结构折叠 使用教程'

def p(text,style=None):
    return doc.add_paragraph(text,style)

def h(text):
    return doc.add_heading(text,level=2)

def steps(items):
    for i,item in enumerate(items,1):
        para=p(f'{i}. {item}')
        para.paragraph_format.left_indent=Cm(.25)
        para.paragraph_format.first_line_indent=Cm(-.25)
        para.paragraph_format.space_after=Pt(3)

fig=0
def picture(name,caption,width=17,maxheight=9):
    global fig
    fig+=1
    path=SHOTS/(name+'.png')
    with Image.open(path) as im: w,hh=im.size
    width=min(width,(maxheight+1.5)*w/hh)
    para=p('');para.paragraph_format.space_after=Pt(0)
    para.paragraph_format.keep_with_next=True
    para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run=para.add_run();inline=run.add_picture(str(path),width=Cm(width))
    inline._inline.docPr.set('descr',caption)
    cap=p(f'图 {fig}  {caption}','Caption');cap.alignment=WD_ALIGN_PARAGRAPH.CENTER

def table(headers,rows,widths=None):
    t=doc.add_table(rows=1,cols=len(headers))
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    if widths is None:widths=[17/len(headers)]*len(headers)
    for col,width in zip(t.columns,widths):col.width=Cm(width)
    for cell,width,text in zip(t.rows[0].cells,widths,headers):
        cell.width=Cm(width);cell.text=text
    for row in rows:
        cells=t.add_row().cells
        for cell,width,text in zip(cells,widths,row):cell.width=Cm(width);cell.text=str(text)
    pr=t._tbl.tblPr
    borders=OxmlElement('w:tblBorders')
    for side in ['top','left','bottom','right','insideH','insideV']:
        e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
    pr.append(borders)
    for i,row in enumerate(t.rows):
        cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
        if i==0:
            repeat=OxmlElement('w:tblHeader');row._tr.get_or_add_trPr().append(repeat)
        for cell in row.cells:
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr=cell._tc.get_or_add_tcPr()
            margins=OxmlElement('w:tcMar')
            for side in ['top','bottom','left','right']:
                m=OxmlElement('w:'+side);m.set(qn('w:w'),'85');m.set(qn('w:type'),'dxa');margins.append(m)
            tcpr.append(margins)
            shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E6EDF5' if i==0 else ('F7F9FC' if i%2==0 else 'FFFFFF'));tcpr.append(shade)
            for para in cell.paragraphs:
                para.paragraph_format.space_after=Pt(0)
                para.paragraph_format.line_spacing=1.12
                for run in para.runs:run.font.size=Pt(9);run.bold=(i==0)
    p('').paragraph_format.space_after=Pt(0)
    return t

chapter_titles=[
 '第一章 安装与启动','第二章 打开第一份 JSON','第三章 编辑 校验与排序',
 '第四章 按结构折叠内容','第五章 查找 替换与树形查看','第六章 对比两份 JSON',
 '第七章 用 JSONPath 提取数据','第八章 转换格式与解包 JSON','第九章 用 JSON Schema 检查结构',
 '第十章 查看统计与整理数据','第十一章 生成测试数据','第十二章 历史记录 设置与常见问题'
]

def chapter(index):
    doc.add_page_break()
    para=doc.add_heading(chapter_titles[index-1],level=1)
    bookmark=OxmlElement('w:bookmarkStart');bookmark.set(qn('w:id'),str(index));bookmark.set(qn('w:name'),f'chapter{index}')
    para._p.append(bookmark)
    end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(index));para._p.append(end)

p('Qudo JSON 工具箱\n使用教程','Title')
p('JSON Workbench 1.0.0  Windows 版','Subtitle')
p('先打开一份数据，跟着做一遍。常用的编辑、折叠、查询和对比都放在前面；转换、Schema 和测试数据生成可以按需要查阅。')
picture('01_main','主界面  左侧切换功能 中间编辑数据 右侧查看结构',maxheight=10.2)
p('本教程使用同一份 demo.json 练习。完整 JSON 和校验用的 Schema 放在文末，可直接复制。截图来自实际程序，均使用演示数据。')
p('适用于已加入结构折叠功能的 Windows 版本。便携包解压后即可运行，无需单独安装 Python。')

doc.add_page_break()
doc.add_heading('目录',level=1)
p('第一次使用，先读前四章。只想查某个功能，可以直接跳到对应章节。')
for i,title in enumerate(chapter_titles,1):
    para=p('')
    link=OxmlElement('w:hyperlink');link.set(qn('w:anchor'),f'chapter{i}')
    run=OxmlElement('w:r');rpr=OxmlElement('w:rPr');font=OxmlElement('w:rFonts');font.set(qn('w:eastAsia'),'Microsoft YaHei');rpr.append(font);run.append(rpr)
    txt=OxmlElement('w:t');txt.text=title;run.append(txt);link.append(run);para._p.append(link)
    para.paragraph_format.space_after=Pt(6)
p('附录一  练习用 JSON')
p('附录二  练习用 JSON Schema')
h('先记住这几个快捷键')
table(['快捷键','操作'],[
 ('Ctrl+O / Ctrl+N','打开文件 / 新建标签'),('Ctrl+S','保存'),
 ('Ctrl+Shift+F / Ctrl+Shift+M','格式化 / 压缩'),('F5','校验'),
 ('Ctrl+F / Ctrl+H','查找 / 替换'),('Ctrl+Z / Ctrl+Y','撤销 / 重做')],[6,11])

chapter(1)
p('拿到 ZIP 包后先完整解压，再打开文件夹运行 JSONWorkbench.exe。不要在压缩软件里直接运行，也不要只把 exe 单独拖出来。')
h('文件要放在一起')
p('程序旁边的 _internal 文件夹存放运行依赖。移动工具时，整个 JSONWorkbench 文件夹一起复制。便携版不需要另外安装 Python，也不用注册账号。')
picture('01_main','程序启动后的主界面',maxheight=8.2)
h('打开和保存文件')
steps(['按 Ctrl+O 选择 JSON 文件，或把文件拖入窗口、标签栏。','还没有文件时，按 Ctrl+N 新建标签，直接粘贴数据。','编辑后按 Ctrl+S 保存；要另存一份，按 Ctrl+Shift+S。'])
p('标签名后面的 * 表示内容还没保存。关闭窗口前看一眼这个标记，尤其是临时粘贴进来的接口响应。设置和历史记录保存在用户目录，不在 exe 旁边。')

chapter(2)
p('从文末附录一复制整段 JSON，粘贴到新标签，保存为 demo.json。后面所有练习都用它，不需要准备接口或数据库。')
picture('02_editor','demo.json 已载入编辑区 右侧显示解析后的结构',maxheight=8.8)
h('试一遍格式化和压缩')
steps(['按 Ctrl+Shift+M，把文档压成紧凑形式。','再按 Ctrl+Shift+F，恢复为分行缩进的格式。','在工具栏把缩进改为 2 空格或 4 空格，再格式化一次。','按 Ctrl+Z 撤销刚才的变化，最后保存文件。'])
h('看懂几个区域就够了')
p('左侧导航负责切换功能。中间是多标签编辑区，右侧是树、问题列表和基础统计。底部状态栏会显示文档状态和操作提示。')
p('屏幕不够宽时，按 Ctrl+B 隐藏左侧导航，按 Ctrl+I 隐藏右侧面板。多个文件可以同时打开，拖动标签就能调整顺序。')
p('普通格式化只整理排版，默认不改变键和数组元素的顺序。1.230、1e5、-0 和大整数等数字写法也会尽量保持原样。')

chapter(3)
p('先在 demo.json 中删掉 project 那一行末尾的逗号，再按 F5。右侧会出现错误，双击问题就能回到对应位置。')
picture('03_validation','缺少逗号时 编辑器标出问题行 右侧给出位置和说明',maxheight=8.7)
h('先看问题 再用修复建议')
p('常见语法错误会提供修复建议。选中问题，读完说明和变更预览再应用。也可以使用“自动修复全部可安全修复的问题”。修改不合适时按 Ctrl+Z。')
p('同一对象里出现两个 name 属于重复键；不同用户各有一个 name 则正常。遇到重复键，需要自己决定保留、改名还是整理成数组。工具会阻止这类文档的格式化、压缩和排序，避免前面的值丢失。')
h('键排序和 JSONC')
p('“键排序”支持字母序、Unicode 顺序和递归处理。数组顺序可能代表消息先后或业务步骤，只有确实需要时才开启数组排序。')
p('带注释的配置文件要切到 JSONC 模式。JSONC 格式化会移除注释，应用前会询问。扩展名为 .json5 时也按 JSONC 处理，不支持单引号、未加引号的键等完整 JSON5 语法。')

chapter(4)
p('长数组挡住后面的字段时，不用一直向下滚。先格式化文档，再点行号旁的小箭头，就能按对象或数组把内容收起来。')
picture('04_folding','users 数组收起后 行号从 4 跳到 23 原始内容仍然保留',maxheight=7.3)
h('按层级展开')
steps(['在 demo.json 中找到 users 行，点击旁边的箭头收起整个数组。','再点一次展开 users，然后收起其中一个用户对象。','在编辑区右键选择“折叠全部”，再按需要逐层展开；恢复时选择“展开全部”。'])
h('折叠后会发生什么')
p('折叠只影响显示。复制、保存和格式化仍然处理完整数据，点击折叠箭头不会增加撤销记录。嵌套状态会保留：先收起内层、再收起外层，重新打开外层后，内层还是收着的。')
p('查找或跳转到隐藏内容时，对应层级会自动展开。没有箭头时，先检查内容是不是全在一行，再确认行号区没有被隐藏。单行对象和数组没有可折叠的内部行。')

chapter(5)
p('找字段时先用 Ctrl+F。需要看层级关系或复制某个节点的路径，再打开树形查看器。两种方式可以配合使用。')
picture('05_tree','在树中选中 Alice 的 name 节点 下方可查看对应路径',maxheight=8.6)
h('查找和替换')
p('按 Ctrl+F 输入 score，Enter 查下一个，Shift+Enter 查上一个，Esc 关闭。可按需要启用区分大小写、全字匹配和正则。')
p('按 Ctrl+H 打开替换。先把 Alice 替换为 Alex 试一次，再撤销。使用“全部替换”前先看匹配数量，避免其他字段里的相同文本也被改掉。正则模式支持捕获组替换。')
h('在树里操作节点')
p('依次展开 users、第一个用户和 name。右键可以复制节点 JSON、键、值或 JSONPath，也可以编辑值、添加子节点和删除节点。第一个用户名的路径是 $.users[0].name。')
p('树中的修改会回写到文本，并可撤销。含重复键或 JSONC 注释时，树只允许查看，先处理这些内容再编辑。')

chapter(6)
p('打开 JSON 对比页面，把 demo.json 放到左右两侧。左侧保留原样，右侧把 Bob 的 score 从 72 改成 82，然后点击“比较”。')
picture('06_diff','左右文档只有 Bob 的 score 不同 下方列出具体差异',maxheight=8.5)
h('读差异 看类型')
p('结果会区分新增、删除、值修改和类型变化。数字 82 与字符串 "82" 也会被识别为不同类型。默认忽略键顺序，因此只调整字段排列通常不会算作数据变化。')
h('数组怎么配对')
table(['配对方式','适用情况'],[('按下标','顺序固定 需要逐项比较'),('按集合','主要关心元素是否存在'),('按键字段','对象数组有 id 等标识字段')],[4.2,12.8])
p('用户列表顺序不同时，可以选“按键字段”，填写 id。时间戳等每次都会变化的字段，可以在忽略字段中排除。比较完成后，可以复制差异，或导出 Markdown、HTML、JSON 报告。')

chapter(7)
p('回到编辑器选中 demo.json，再打开 JSONPath 页面，从编辑器载入数据。输入表达式，点击运行查询。截图中的表达式会找出分数不低于 90 的用户姓名。')
picture('07_jsonpath','查询结果为 Alice 同时给出它在文档中的路径',maxheight=7.5)
table(['想取什么','JSONPath'],[
 ('整个文档','$'),('项目名称','$.project'),('第一个用户','$.users[0]'),
 ('所有用户名','$.users[*].name'),('最后一个用户','$.users[-1]'),
 ('启用的用户','$.users[?(@.active == true)]'),
 ('分数不低于 90 的用户姓名','$.users[?(@.score >= 90)].name'),
 ('各层级中的 name 字段','$..name')],[7.1,9.9])
p('结果可以复制或导出；位置可用时，可以定位到树或编辑器。没有结果先检查大小写、数组下标和数据类型。编辑器里的数据改过后，要重新载入，再运行查询。')

chapter(8)
p('CSV 更适合字段相近的多条记录。先取出用户数组里的 id、name、score 三个字段，再到数据转换页选择 JSON 转 CSV。截图使用的是简化后的两条用户记录。')
picture('08_converter','左侧设置分隔符和表头 右侧显示 CSV 输出',maxheight=8.4)
h('转换后先检查输出')
steps(['粘贴输入，或从编辑器载入。','选择转换方向，设置分隔符、表头等参数，然后转换。','检查警告和输出，再复制、保存，或发送到编辑器继续处理。'])
p('JSON 与 XML、YAML 互转也按这个顺序操作。嵌套对象、数组、空值和高精度数字在目标格式中可能有不同表示方式；需要时调整扁平化、数组处理和类型推断选项。')
h('解开字符串里的 JSON')
p('日志里出现 "{\\"code\\":200,\\"data\\":{\\"id\\":1001}}" 这样的内容时，外层其实是字符串。使用工作区的解包提示，或转换页的字符串化 JSON 解包功能，可以拿到里面的对象。多层包裹也能处理，工作区解包支持撤销。')

chapter(9)
p('语法校验检查 JSON 能不能解析，Schema 则用来检查字段和取值是否符合约定。先在编辑器选中 demo.json，到 Schema 页面载入待验证数据，再粘贴附录二的规则。')
picture('09_schema','把 Bob 的分数改成 120 后 校验指出它超过了 maximum 100',maxheight=8.2)
h('跟着试三种错误')
steps(['先验证原始数据，结果应通过。','把一个用户的 score 改成 120，重新载入数据并验证，查看 maximum 错误。','恢复分数，再试着删除 name 或把 id 改成字符串，分别查看必填项和类型错误。'])
h('没有规则时可以先推断')
p('点击“从文档推断”可生成 Schema 初稿，再手动补充业务要求。样本里每次都出现的字段，不一定在业务上必填；分数上限、字符串长度等也需要自己确定。')
p('工具支持本地引用，拒绝远程 $ref。部分 Schema 关键字尚未完整支持，查看错误时也要看警告。验证结果可以导出，便于和接口说明一起保存。')

chapter(10)
p('接口响应突然变大时，可以先打开统计页面载入当前文档，看看是长字符串、大数组，还是某段嵌套数据占了主要空间。')
picture('10_statistics','统计页显示节点计数 体积热点和结构分析',maxheight=8)
h('检查空值和重复内容')
p('在实用工具里选择空值扫描，可以按选项查找 null、空字符串、空数组和空对象。练习数据中 Bob 的 tags 是空数组，可以用它验证扫描结果。')
p('数组去重可以按完整元素，也可以按 id 等字段。按字段去重前先看保留第一条还是最后一条，因为相同 id 的记录，其他内容未必相同。')
h('拆分和合并')
p('数组可以按数量分块，也可以按字段分组。要保存成多个文件时，使用保存分片功能选择文件夹。')
p('合并文档前先选好合并方式，以及同名字段和数组的处理策略。输出确认无误后再保存，或发送到编辑器。工具页通常读取当前编辑器文档，运行前先确认选中了正确标签。')

chapter(11)
p('准备接口样本时，可以直接生成几条测试数据。打开数据生成页，选择字段表模式，先沿用默认字段，再按需要调整。')
picture('11_generator','数量设为 3 种子设为 2026 下方显示生成结果',maxheight=8.4)
h('按字段生成')
steps(['设置字段名和类型，例如 id 用整数、name 用姓名或字符串、score 用数字。','按需要填写范围、长度、枚举或数组长度，再设置生成数量。','点击生成，检查输出后复制、保存，或发送到编辑器。'])
h('用 Schema 或固定种子')
p('已有 Schema 时可以切换生成方式，粘贴规则生成示例。复杂规则不一定都能完整满足，需要检查警告；必要时把结果再送到 Schema 页面验证。')
p('想重复得到同一份数据，就填写整数种子，例如 2026。参数和种子相同时可以复现输出，留空则随机生成。记录问题时把参数和种子一起保存，之后更容易重现。')

chapter(12)
p('按 Ctrl+, 打开设置。外观、编辑器和解析选项可以按习惯调整；隐私页决定哪些操作会留下记录。')
picture('12_privacy','隐私设置中 历史记录开启 但保存 JSON 原文未勾选',width=12,maxheight=7.4)
p('历史页可以查看文件、格式化、查询和 Schema 校验记录，但默认不保存 JSON 原文。未保存的新标签关闭后，不一定能从历史找回完整内容；要留的数据还是及时存成文件。')
table(['遇到的问题','先检查这里'],[
 ('没有折叠箭头','先格式化 确认行号区没有隐藏 单行结构不显示箭头'),
 ('格式化被阻止','检查语法错误和重复键'),
 ('树不能编辑','查看是否有重复键或 JSONC 注释'),
 ('查询或验证像是旧结果','重新从编辑器载入数据 再执行操作'),
 ('大文件没有高亮或不能跳转','可能触发高亮阈值 或未收集节点偏移'),
 ('exe 无法启动','完整解压 保持 _internal 和 exe 在同一文件夹')],[4.6,12.4])

def code(text):
    para=p('')
    para.paragraph_format.line_spacing=Pt(12.4)
    para.paragraph_format.space_after=Pt(0)
    para.paragraph_format.keep_together=True
    r=para.add_run(text)
    r.font.name='Consolas';r.font.size=Pt(9)
    r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Microsoft YaHei')

doc.add_page_break()
doc.add_heading('附录一 练习用 JSON',level=1)
p('复制整段到新标签，保存为 demo.json。Alice 的分数是 95，Bob 是 72；Bob 的 tags 为空数组。')
code((WORK/'demo.json').read_text(encoding='utf-8'))
h('CSV 转换用的简化数组')
code(json.dumps([{'id':1001,'name':'Alice','score':95},{'id':1002,'name':'Bob','score':72}],indent=2))

doc.add_page_break()
doc.add_heading('附录二 练习用 JSON Schema',level=1)
p('这份规则要求 project 和 users 存在，每个用户都要有 id、name、score，且分数在 0 到 100 之间。它只约束列出的内容，没有禁止额外字段。')
# Keep the schema readable and compact enough to copy from one page.
schema='''{
  "type": "object",
  "required": ["project", "users"],
  "properties": {
    "project": {"type": "string"},
    "users": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "name", "score"],
        "properties": {
          "id": {"type": "integer"},
          "name": {"type": "string", "minLength": 1},
          "score": {
            "type": "number",
            "minimum": 0,
            "maximum": 100
          }
        }
      }
    }
  }
}'''
json.loads(schema)
code(schema)
h('练习完成后')
p('把改过的数据恢复到附录一的版本，重新载入后再校验，应当通过。以后检查自己的接口数据时，换成实际业务规则即可。')

path=OUT/'Qudo_JSON_工具箱使用教程.docx'
doc.save(path)
print(path)
print('chapters',len(chapter_titles),'screenshots',fig)
