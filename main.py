from views import Stream,Toggle
from core import *
import threading,html
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

def button(label,fn,kind=''):
 b=QPushButton(label);b.setObjectName(kind);b.setCursor(Qt.PointingHandCursor);b.clicked.connect(fn);return b
def label(s,kind=''):
 a=QLabel(s);a.setTextFormat(Qt.PlainText);a.setObjectName(kind);return a
def box(parent,vertical=True,name='',pad=0):
 w=QFrame();w.setObjectName(name);parent.addWidget(w)
 l=(QVBoxLayout if vertical else QHBoxLayout)(w);l.setContentsMargins(pad,pad,pad,pad);l.setSpacing(12);return l
def browser():
 b=QTextBrowser();b.setOpenLinks(False);b.anchorClicked.connect(lambda u:QDesktopServices.openUrl(u) if u.scheme() in ('https','http') else None)
 b.document().setDocumentMargin(12);return b
def read(p):return json.loads(p.read_text(encoding='utf8'))
class Window(QWidget):
 progress=pyqtSignal(str)
 finish=pyqtSignal(object,str)
 def __init__(self):
  super().__init__();self.d=None;self.busy=False
  self.setWindowTitle('帧记   ·   FrameNote');self.resize(min(1360,QApplication.primaryScreen().availableGeometry().width()-34),min(850,QApplication.primaryScreen().availableGeometry().height()-60));self.setMinimumSize(940,600)
  base=QHBoxLayout(self);base.setContentsMargins(0,0,0,0);base.setSpacing(0)
  side=box(base,True,'side',16);side.parentWidget().setFixedWidth(210)
  brand=box(side,False);brand.setSpacing(8)
  icon=QLabel();icon.setPixmap(QIcon(str(root/'logo.ico')).pixmap(32,32));brand.addWidget(icon)
  brand.addWidget(label('帧记  FrameNote','logo'));brand.addStretch()
  self.new=button('＋   新建笔记',self.reset,'new');side.addWidget(self.new)
  self.imp=button('导入本地文件',self.importfile,'dark');side.addWidget(self.imp)
  side.addSpacing(16);side.addWidget(label('   最近的视频','muted'))
  self.history=QListWidget();self.history.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.history.setTextElideMode(Qt.ElideRight);self.history.currentItemChanged.connect(self.choose);side.addWidget(self.history)
  self.remove=button('删除当前笔记',self.delete,'dark');side.addWidget(self.remove)
  side.addWidget(button('使用说明与隐私',self.help,'dark'))
  main=box(base,True,'',22)
  row=box(main,False)
  self.link=QLineEdit();self.link.setPlaceholderText('粘贴 YouTube 或哔哩哔哩视频链接');self.link.returnPressed.connect(self.start);row.addWidget(self.link)
  self.go=button('生成摘要',self.start,'primary');row.addWidget(self.go)
  self.status=label('','muted');main.addWidget(self.status);self.status.hide()
  self.bar=QProgressBar();self.bar.setRange(0,0);self.bar.setFixedHeight(4);self.bar.hide();main.addWidget(self.bar)
  self.title=label('','title');self.title.setWordWrap(True);self.title.setMaximumHeight(68);main.addWidget(self.title)
  panels=box(main,False);main.setStretchFactor(panels.parentWidget(),1)
  left=box(panels,True,'card',12);right=box(panels,True,'card',14)
  panels.setStretch(0,6);panels.setStretch(1,5)
  nav=box(left,False)
  seg=box(nav,False,'seg',4);seg.setSpacing(2);self.tabs=QButtonGroup(self)
  for i,name in enumerate(['摘要','原文']):
   b=button(name,lambda:self.switch(),'tab');b.setCheckable(True);self.tabs.addButton(b,i);seg.addWidget(b)
  self.tabs.button(0).setChecked(True);nav.addStretch()
  nav.addWidget(button('原视频',self.open,'plain'));nav.addWidget(button('导出',self.export,'plain'))
  self.note=Stream(self);left.addWidget(self.note,1)
  self.raw=browser();left.addWidget(self.raw,1)
  top=box(right,False);top.addWidget(label('视频问答','heading'));top.addStretch()
  top.addWidget(label('联网补充','small'));self.web=Toggle();top.addWidget(self.web)
  self.chat=Stream(self);right.addWidget(self.chat,1)
  self.hint=button('有哪些可以直接实践的建议？',lambda:self.q.setText('有哪些可以直接实践的建议？'),'chip');right.addWidget(self.hint)
  line=box(right,False);self.q=QLineEdit();self.q.setPlaceholderText('针对视频提问…');self.q.returnPressed.connect(self.ask);line.addWidget(self.q)
  self.send=button('发送',self.ask,'primary');line.addWidget(self.send)
  self.progress.connect(self.notice);self.finish.connect(self.done)
  self.reload()
 def help(self):
  QMessageBox.information(self,'帧记','粘贴单条视频链接并生成摘要。优先使用平台字幕，缺少字幕时临时下载音频并在本地转写。仅分析语音和字幕，不读取画面。\n\n需保持本机 Codex 登录并能联网，会使用账号额度。标题、转写、问题和近期对话会发送至 Codex。开启联网补充会搜索网页。\n\n笔记和问答保存在程序的 notes 文件夹。再次提交同一链接会重新生成摘要，保留对话。受限视频可能无法访问。')
 def reload(self,target=None):
  self.history.clear();idx=0
  for p in sorted(db.glob('*.json'),key=lambda x:-x.stat().st_mtime):
   try:d=read(p)
   except Exception:continue
   if target==d['url']:idx=self.history.count()
   title=d['title'].replace('【双语字幕】','')
   fm=self.history.fontMetrics();n=1
   while n<len(title) and fm.horizontalAdvance(title[:n+1])<151:n+=1
   it=QListWidgetItem(title[:n]+('\n'+fm.elidedText(title[n:],Qt.ElideRight,151) if n<len(title) else ''));it.setToolTip(d['title']);it.setData(Qt.UserRole,str(p));self.history.addItem(it)
  if self.history.count():self.history.setCurrentRow(idx)
  else:self.reset()
 def reset(self):
  self.history.setCurrentRow(-1);self.d=None;self.link.clear();self.q.clear();self.title.setText('从一个视频开始');self.status.hide();self.tabs.button(0).setChecked(True);self.render();self.link.setFocus()
 def choose(self,it):
  if not it:return
  self.d=d=read(Path(it.data(Qt.UserRole)));self.link.setText(d['url']);self.title.setText(d['title']);self.status.hide();self.q.clear();self.tabs.button(0).setChecked(True);self.render()
 def notice(self,s):
  self.status.setText(s);self.status.show()
 def switch(self):
  raw=self.tabs.checkedId()==1
  self.note.setVisible(not raw);self.raw.setVisible(raw)
  if raw:self.raw.setPlainText(self.d['text'] if self.d else '请先添加视频。')
 def render(self):
  d=self.d
  self.note.summary((d['summary'] or '已保留原文，请点击生成摘要重试。') if d else '粘贴视频链接或导入文件，即可生成带时间点的章节摘要。')
  self.switch();self.chat.messages(d['chat'] if d else [])
  self.hint.setVisible(bool(d) and not d['chat'])
  for b in (self.send,self.q,self.hint,self.remove):b.setEnabled(bool(d) and not self.busy)
 def open(self):
  if self.d:
   u=QUrl(self.d['url'])
   if u.scheme()=='https' or (u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in '.mp4 .webm .mov .mkv .mp3 .wav .m4a .flac .srt .vtt .txt'.split()):QDesktopServices.openUrl(u)
 def export(self):
  if not self.d:return
  p,_=QFileDialog.getSaveFileName(self,'导出完整笔记','视频笔记.md','Markdown (*.md)')
  if p:
   d=self.d
   try:Path(p).write_text('# '+d['title']+'\n\n'+d['url']+'\n\n'+d['summary']+'\n\n'+'\n\n'.join('## '+q+'\n\n'+a for q,a in d['chat'])+'\n\n'+d['text'],encoding='utf8')
   except Exception as e:QMessageBox.warning(self,'无法保存',str(e))
 def delete(self):
  if self.d and QMessageBox.question(self,'删除笔记','删除这条本地笔记、原文与问答？')==QMessageBox.Yes:
   Path(self.history.currentItem().data(Qt.UserRole)).unlink();self.reload()
 def importfile(self):
  p,_=QFileDialog.getOpenFileName(self,'选择视频、音频或字幕','','媒体与字幕 (*.mp4 *.webm *.mov *.mkv *.mp3 *.wav *.m4a *.flac *.srt *.vtt *.txt)')
  if p:self.run(Path(p).as_uri(),'',p)
 def start(self):
  if self.d and self.link.text()==self.d['url']:self.run(self.d['url'],'');return
  try:link=clean(self.link.text())
  except Exception as e:self.notice(str(e));return
  self.run(link,'')
 def ask(self):
  if self.d and self.q.text().strip():self.run(self.d['url'],self.q.text().strip())
 def run(self,link,q,path=None):
  if self.busy:return
  web=self.web.isChecked();self.lock(True);self.notice('准备中…')
  self.pending=q
  if q:self.q.clear();self.chat.messages(self.d['chat'],q);self.hint.hide()
  def work():
   d=None
   try:
    p=db/(hashlib.sha256(link.encode()).hexdigest()+'.json')
    d=local(path,self.progress.emit) if path else read(p) if p.exists() else fetch(link,self.progress.emit)
    save(d);generate(d,q,web,self.progress.emit);self.finish.emit(d,'')
   except Exception as e:self.finish.emit(d,str(e)[:520])
  threading.Thread(target=work,daemon=True).start()
 def lock(self,x):
  self.busy=x;self.bar.setVisible(x)
  for b in (self.history,self.new,self.imp,self.remove,self.go,self.link,self.web,self.send,self.q,self.hint):b.setEnabled(not x)
 def done(self,d,error):
  self.lock(False);old=self.pending
  if d:self.reload(d['url'])
  else:self.render()
  if error:
   self.q.setText(old);self.notice('未完成，请检查网络、视频权限或 Codex 登录状态');QMessageBox.warning(self,'处理未完成',error)
 def closeEvent(self,e):
  if self.busy:e.ignore();self.status.setText('任务进行中，请等待完成后关闭')
if __name__=='__main__':
 QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
 app=QApplication(sys.argv);app.setStyle('Fusion');app.setWindowIcon(QIcon(str(root/'logo.ico')))
 app.setStyleSheet("""
 QWidget{font:14px 'Microsoft YaHei UI';color:#1b243e;background:#f4f6fc}
 QFrame#side,QFrame#side QFrame,QFrame#side QLabel,QListWidget{background:#161d38;color:#eef1ff;border:none}
 QLabel#logo{font-size:16px;font-weight:bold;padding:14px 0;color:white}
 QLabel#title{font-size:20px;font-weight:bold} QLabel#heading{font-size:17px;font-weight:bold}
 QLabel#muted{color:#73809c;font-size:12px} QFrame#side QLabel#muted{color:#9ca8ca}
 QListWidget::item{padding:12px 10px;border-radius:7px;margin:2px 0}
 QListWidget::item:selected,QPushButton#dark:hover{background:#343d63;color:white}
 QFrame#card{background:white;border:1px solid #e3e7f1;border-radius:16px}
 QFrame#card QWidget{background:transparent}
 QPushButton,QFrame#card QPushButton{background:#eff2fb;border:none;border-radius:8px;padding:9px;color:#475578}
 QPushButton#primary,QPushButton#new,QFrame#card QPushButton#primary{background:#594bed;color:white;font-weight:bold;padding:12px 18px}
 QPushButton#dark{background:#202945;color:#bdc8e8}
 QPushButton:hover,QFrame#card QPushButton:hover,QPushButton#primary:hover,QPushButton#new:hover,QFrame#card QPushButton#primary:hover{background:#796cfa;color:white}
 QFrame#card QPushButton#chip{color:#594bed;background:#f2f1ff}
 QLineEdit,QFrame#card QLineEdit{border:1px solid #dce1ef;border-radius:9px;background:white;padding:11px}
 QTextBrowser{border:none;font-size:15px;selection-background-color:#7869ed}

 QFrame#card QFrame#seg{background:#eef0f6;border-radius:11px}
 QFrame#card QPushButton#tab{background:transparent;padding:6px 15px;color:#667086}
 QFrame#card QPushButton#tab:checked{background:white;color:#5142dc;font-weight:bold}
 QFrame#card QPushButton#plain{background:transparent;color:#596478;padding:7px 5px}
 QFrame#card QPushButton#plain:hover{background:#eeedff;color:#5844db}
 QFrame#card QFrame#lead{background:#f0efff;border-radius:14px}
 QLabel#accent{font-size:14px;color:#5845d9;font-weight:bold}
 QLabel#leadText{font-size:16px;color:#29254b;font-weight:bold}
 QLabel#section{font-size:18px;color:#181d33;font-weight:bold;padding-top:6px}
 QLabel#body,QLabel#reply{font-size:15px;color:#475269}
 QLabel#chapterTitle{font-size:16px;color:#202841;font-weight:bold}
 QFrame#card QFrame#chapter{border-top:1px solid #edf0f6}
 QFrame#card QPushButton#time{font: bold 14px 'Consolas';color:#5947d9;background:#f0efff;padding:0px}
 QFrame#card QPushButton#time:hover{background:#dedbff}
 QFrame#card QFrame#question{background:#5c4fea;border-radius:15px;border-bottom-right-radius:4px}
 QFrame#card QFrame#answer{background:#f4f6fa;border-radius:15px;border-top-left-radius:4px}
 QLabel#mine{color:white;font-size:15px}
 QLabel#small{color:#606b82;font-size:13px}
 QScrollBar:vertical{width:6px;background:transparent;margin:0}
 QScrollBar::handle:vertical{background:#d9deeb;min-height:40px;border-radius:3px}
 QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
 QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:none}
 
 QProgressBar{border:none}QProgressBar::chunk{background:#6358ed}
 """)
 win=Window();win.show()
 if '--check' in sys.argv:
  if '--small' in sys.argv:win.resize(960,630)
  QTimer.singleShot(400,lambda:(win.grab().save(sys.argv[-1]),app.quit()))
 sys.exit(app.exec_())

