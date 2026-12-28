import re,html
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

class Toggle(QPushButton):
 def __init__(self):
  super().__init__();self.setFixedSize(40,23);self.setCheckable(True);self.setCursor(Qt.PointingHandCursor);self.setAccessibleName('联网补充')
 def paintEvent(self,e):
  p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen)
  p.setBrush(QColor('#5b50e6' if self.isChecked() else '#ccd2df'));p.drawRoundedRect(0,0,40,23,11,11)
  p.setBrush(QColor('white'));p.drawEllipse(20 if self.isChecked() else 3,3,17,17)

def inline(s):
 s=html.escape(s)
 s=re.sub(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',r'<a href="\2" style="color:#574bdb">\1</a>',s)
 s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
 s=re.sub(r'`([^`]+)`',r'<b>\1</b>',s)
 return re.sub(r'\[(\d+:\d+(?::\d+)?(?:[–—-]\d+:\d+)?)\]',r'<span style="color:#6155be">\1</span>',s)
def prose(s):
 lines=[]
 for t in s.splitlines():
  t=t.strip()
  if not t:continue
  if t.startswith('#'):lines.append('<p style="margin-top:15px;font-size:16px"><b>'+inline(t.lstrip('# '))+'</b></p>')
  elif t.startswith(('- ','* ')):lines.append('<p style="margin-top:6px">•　'+inline(t[2:])+'</p>')
  else:lines.append('<p style="margin-top:7px">'+inline(t)+'</p>')
 return ''.join(lines)

class Stream(QScrollArea):
 def __init__(self,owner):
  super().__init__();self.owner=owner;self.setWidgetResizable(True);self.setFrameShape(QFrame.NoFrame);self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.reset()
 def reset(self):
  w=QWidget();self.col=QVBoxLayout(w);self.col.setAlignment(Qt.AlignTop);self.col.setContentsMargins(1,2,9,12);self.col.setSpacing(10)
  self.col.setSizeConstraint(QLayout.SetMinAndMaxSize);self.setWidget(w);self.last=None;self.details=[]
 def group(self,where,kind='',pad=0,row=False):
  f=QFrame();f.setObjectName(kind);where.addWidget(f)
  l=(QHBoxLayout if row else QVBoxLayout)(f);l.setContentsMargins(pad,pad,pad,pad);l.setSpacing(7);return l
 def txt(self,l,s,kind='body'):
  a=QLabel();a.setObjectName(kind);a.setWordWrap(True);a.setTextFormat(Qt.RichText)
  a.setTextInteractionFlags(Qt.TextSelectableByMouse|Qt.LinksAccessibleByMouse)
  a.linkActivated.connect(lambda x:QDesktopServices.openUrl(QUrl(x)) if x.startswith(('https://','http://')) else None)
  a.setText('<div style="line-height:135%">'+s+'</div>')
  a.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Minimum);l.addWidget(a);return a
 def chapter(self,t,title,body,idx):
  row=self.group(self.col,'chapter',0,True);row.setContentsMargins(1,11,2,4);row.setSpacing(13)
  badge=QPushButton(t or '%02d'%idx);badge.setObjectName('time');badge.setFixedSize(78 if len(t)>6 else 60,28)
  if t and self.owner.d['url'].startswith('https:'):
   badge.setCursor(Qt.PointingHandCursor);badge.setToolTip('从此处播放原视频');badge.clicked.connect(lambda:self.jump(t))
  else:badge.setEnabled(False)
  row.addWidget(badge,0,Qt.AlignTop)
  info=self.group(row);info.setSpacing(2)
  if title:self.txt(info,inline(title),'chapterTitle')
  if body:
   detail=self.txt(info,inline(body))
   if title:self.details.append(detail)
 def jump(self,t):
  seconds=0
  for v in t.split(':'):seconds=seconds*60+int(v)
  u=QUrl(self.owner.d['url']);q=QUrlQuery(u);q.removeAllQueryItems('t');q.addQueryItem('t',str(seconds));u.setQuery(q);QDesktopServices.openUrl(u)
 def summary(self,s):
  self.reset();intro=[];sections=[];section=None
  for line in s.splitlines():
   line=line.strip()
   if not line or line=='---':continue
   if line.startswith('#'):
    h=line.strip('# *')
    if '核心结论' in h:continue
    section=[];sections.append((h,section));continue
   if section is None and not line.startswith('- '):intro.append(re.sub(r'^\[\d+:\d+\]\s*','',line));continue
   if section is None:section=[];sections.append(('章节',section))
   section.append(line)
  if intro:
   card=self.group(self.col,'lead',17);self.txt(card,'核心结论','accent');self.txt(card,'<br>'.join(map(inline,intro)),'leadText')
  for h,lines in sections:
   if not lines:continue
   if '章节' in h:
    nav=self.group(self.col,row=True)
    self.txt(nav,'章节导览　<span style="color:#8e95a8;font-size:13px">'+str(len(lines))+' 节</span>','section')
    view=QPushButton('仅看标题');view.setObjectName('plain');view.setCursor(Qt.PointingHandCursor);view.setCheckable(True)
    view.toggled.connect(lambda x,b=view:self.compact(x,b));nav.addWidget(view)
   else:self.txt(self.col,inline(h),'section')
   for i,line in enumerate(lines,1):
    m=re.match(r'^(?:[-*] |\d+[.、] )?\s*(?:\[([0-9]+:[0-9]{2}(?::[0-9]{2})?)\]\s*)?(?:\*\*(.+?)\*\*\s*[：:]?\s*)?(.*)',line)
    t,title,body=m.groups();self.chapter(t or '',(title or '').rstrip('：:'),body,i)
 def compact(self,on,b):
  b.setText('展开详情' if on else '仅看标题')
  for a in self.details:a.setHidden(on)
 def bubble(self,s,mine):
  row=self.group(self.col,row=True);row.setSpacing(0)
  if mine:row.addStretch(1)
  card=self.group(row,'question' if mine else 'answer',14)
  if mine:
   font=QFont("Microsoft YaHei UI");font.setPixelSize(15);card.parentWidget().setMaximumWidth(max(70,QFontMetrics(font).horizontalAdvance(s)+37));self.last=row.parentWidget()
  else:row.addSpacing(18)
  row.setStretch(1 if mine else 0,5)
  if mine:row.setStretch(0,1)
  self.txt(card,html.escape(s) if mine else prose(s),'mine' if mine else 'reply')
 def messages(self,chat,pending=''):
  self.reset()
  for q,a in chat:
   self.bubble(q,True);self.bubble(a,False)
  if pending:self.bubble(pending,True);self.bubble('正在整理回答…',False)
  if not chat and not pending:
   self.col.addSpacing(32);self.txt(self.col,'想深入了解哪一点？','section');self.txt(self.col,'问问视频里的细节，或开启联网补充查找相关资料。')
  QTimer.singleShot(80,self.scrollLast)
 def scrollLast(self):
  if self.last:self.verticalScrollBar().setValue(self.last.y())
