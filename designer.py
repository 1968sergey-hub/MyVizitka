from PySide6.QtWidgets import *
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPainter,QPen,QColor,QPixmap,QShortcut,QKeySequence
from core import *
NAMES={'custom':('Текст','Text'),'photo':('Фото','Photo'),'logo':('Логотип','Logo'),'name':('Имя','Name'),'job':('Должность','Job'),'org':('Организация','Organization'),'contacts':('Контакты','Contacts'),'qr':('QR','QR'),'backText':('Текст оборота','Back text')}
class Canvas(QWidget):
    def __init__(self,editor):super().__init__();self.e=editor;self.setMinimumSize(420,300);self.drag=None;self.setMouseTracking(True)
    def area(self):
        w,h=self.width()-64,self.height()-64;ratio=self.e.w/self.e.h;w=min(w,h*ratio);h=w/ratio;return QRectF((self.width()-w)/2,(self.height()-h)/2,w,h)
    def object_rect(self,o):
        a=self.area();return QRectF(a.x()+o['x']*a.width(),a.y()+o['y']*a.height(),o['w']*a.width(),o['h']*a.height())
    def paintEvent(self,event):
        p=QPainter(self);p.fillRect(self.rectWidget(),QColor('#10151c'));a=self.area(); c=self.e.working();im=render(c,self.e.w,self.e.h,self.e.back);b=io.BytesIO();im.save(b,format='PNG');pix=QPixmap();pix.loadFromData(b.getvalue());p.drawPixmap(a,pix,QRectF(pix.rect()));p.setPen(QColor('#b9a577'));p.drawRect(a)
        for i in range(int(self.e.w)+1):
            x=a.x()+a.width()*i/self.e.w;p.drawLine(QPointF(x,a.y()- (10 if i%5==0 else 4)),QPointF(x,a.y()));
            if i%10==0:p.drawText(QPointF(x,a.y()-13),str(i))
        for i in range(int(self.e.h)+1):
            y=a.y()+a.height()*i/self.e.h;p.drawLine(QPointF(a.x()-(10 if i%5==0 else 4),y),QPointF(a.x(),y));
            if i%10==0:p.drawText(QPointF(a.x()-29,y+4),str(i))
        if self.e.grid.isChecked():
            p.setPen(QPen(QColor(160,160,160,100),1,Qt.DotLine));
            for i in range(5,int(self.e.w),5):x=a.x()+a.width()*i/self.e.w;p.drawLine(QPointF(x,a.top()),QPointF(x,a.bottom()))
            for i in range(5,int(self.e.h),5):y=a.y()+a.height()*i/self.e.h;p.drawLine(QPointF(a.left(),y),QPointF(a.right(),y))
        if self.e.idx>=0:
            r=self.object_rect(self.e.arr[self.e.idx]);p.setPen(QPen(QColor('#64b5f6'),2));p.drawRect(r);p.fillRect(QRectF(r.right()-5,r.bottom()-5,10,10),QColor('white'))
    def rectWidget(self):return super().rect()
    def mousePressEvent(self,event):
        if event.button()!=Qt.LeftButton:return
        pos=event.position();i=self.e.idx
        if i>=0:
            r=self.object_rect(self.e.arr[i]);
            if QRectF(r.right()-9,r.bottom()-9,18,18).contains(pos):self.e.snapshot();self.drag=(pos,copy.deepcopy(self.e.arr[i]),True);return
        for i in reversed(range(len(self.e.arr))):
            if self.e.arr[i].get('visible',True) and self.object_rect(self.e.arr[i]).contains(pos):self.e.select(i);self.e.snapshot();self.drag=(pos,copy.deepcopy(self.e.arr[i]),False);return
    def mouseMoveEvent(self,event):
        if not self.drag:return
        pos,old,resize=self.drag;a=self.area();d=event.position()-pos;dx=d.x()/a.width();dy=d.y()/a.height();o=self.e.arr[self.e.idx]
        if self.e.snap.isChecked():dx=round(dx*self.e.w)/self.e.w;dy=round(dy*self.e.h)/self.e.h
        if resize:o.update(w=max(.04,min(1-old['x'],old['w']+dx)),h=max(.04,min(1-old['y'],old['h']+dy)))
        else:o.update(x=max(0,min(1-old['w'],old['x']+dx)),y=max(0,min(1-old['h'],old['y']+dy)))
        self.e.sync();self.update()
    def mouseReleaseEvent(self,event):self.drag=None
class Editor(QDialog):
    def __init__(self,parent,c,w,h,back,english):
        super().__init__(parent);self.c=copy.deepcopy(c);self.w=w;self.h=h;self.back=back;self.en=english;self.arr=objects(c,back);self.idx=-1;self.undo=[];self.redo=[];self.busy=False;self.setWindowTitle(self.t('Конструктор визитки','Card designer'));self.resize(1100,700);root=QVBoxLayout(self);bar=QHBoxLayout();root.addLayout(bar)
        def button(l,a,b,fn):q=QPushButton(self.t(a,b));q.clicked.connect(fn);l.addWidget(q);return q
        button(bar,'Отменить','Undo',self.undo_action);button(bar,'Повторить','Redo',self.redo_action);button(bar,'Сбросить макет','Reset layout',self.reset);self.grid=QCheckBox(self.t('Сетка 5 мм','5 mm grid'));self.snap=QCheckBox(self.t('Шаг 1 мм','1 mm snap'));bar.addWidget(self.grid);bar.addWidget(self.snap);bar.addStretch();body=QHBoxLayout();root.addLayout(body,1);self.canvas=Canvas(self);body.addWidget(self.canvas,1);self.grid.toggled.connect(self.canvas.update);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);scroll.setMinimumWidth(310);scroll.setMaximumWidth(390);controls=QWidget();panel=QVBoxLayout(controls);scroll.setWidget(controls);body.addWidget(scroll);self.list=QListWidget();self.list.setMaximumWidth(260);panel.addWidget(self.list);self.list.currentRowChanged.connect(self.select);row=QHBoxLayout();panel.addLayout(row);button(row,'Ниже','Down',lambda:self.layer(-1));button(row,'Выше','Up',lambda:self.layer(1));form=QFormLayout();panel.addLayout(form);self.spins={}
        for key,label in [('x','X (mm)'),('y','Y (mm)'),('w',self.t('Ширина (мм)','Width (mm)')),('h',self.t('Высота (мм)','Height (mm)')),('size',self.t('Размер текста','Text size')),('opacity',self.t('Прозрачность %','Opacity %'))]:
            s=QDoubleSpinBox();s.setRange(0,200);s.setDecimals(1);form.addRow(label,s);self.spins[key]=s;s.editingFinished.connect(self.properties)
        self.align=QComboBox();self.align.addItems([self.t('Слева','Left'),self.t('По центру','Center'),self.t('Справа','Right')]);form.addRow(self.t('Выравнивание','Alignment'),self.align);self.align.currentIndexChanged.connect(self.properties)
        for key,label,lo,hi in [('tracking',self.t('Трекинг % em','Tracking % em'),-10,50),('leading',self.t('Интерлиньяж %','Leading %'),70,250)]:
            sp=QDoubleSpinBox();sp.setRange(lo,hi);sp.setDecimals(0);form.addRow(label,sp);self.spins[key]=sp;sp.editingFinished.connect(self.properties)
        button(panel,'Выровнять объекты','Align objects',self.align_objects);self.visible=QCheckBox(self.t('Показывать объект','Show object'));panel.addWidget(self.visible);self.visible.toggled.connect(self.properties);button(panel,'Цвет текста','Text color',self.color);button(panel,'Добавить текст','Add text',self.add_text);button(panel,'Изменить текст','Edit text',self.edit_text);button(panel,'Удалить текст','Delete text',self.delete_text);button(panel,'Шрифт Windows','Windows font',self.choose_font);panel.addStretch();box=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel);root.addWidget(box);box.accepted.connect(self.accept);box.rejected.connect(self.reject);self.shortcuts=[QShortcut(QKeySequence('Ctrl+Z'),self),QShortcut(QKeySequence('Ctrl+Y'),self)];self.shortcuts[0].activated.connect(self.undo_action);self.shortcuts[1].activated.connect(self.redo_action);self.populate(0)
    def t(self,a,b):return b if self.en else a
    def working(self):c=copy.deepcopy(self.c);c.setdefault('desktopLayout',{})['back' if self.back else 'front']=self.arr;return c
    def snapshot(self):self.undo.append(copy.deepcopy(self.arr));self.undo=self.undo[-100:];self.redo.clear()
    def undo_action(self):
        if self.undo:self.redo.append(copy.deepcopy(self.arr));self.arr=self.undo.pop();self.populate(self.idx)
    def redo_action(self):
        if self.redo:self.undo.append(copy.deepcopy(self.arr));self.arr=self.redo.pop();self.populate(self.idx)
    def reset(self):self.snapshot();self.arr=default_layout(self.back);self.populate(0)
    def populate(self,i):self.list.blockSignals(True);self.list.clear();self.list.addItems([NAMES[o['key']][int(self.en)] for o in self.arr]);self.list.blockSignals(False);self.select(max(0,min(i,len(self.arr)-1)))
    def select(self,i):
        if i<0:return
        self.idx=i;self.list.blockSignals(True);self.list.setCurrentRow(i);self.list.blockSignals(False);self.sync();self.canvas.update()
    def sync(self):
        self.busy=True;o=self.arr[self.idx]
        for k,s in self.spins.items():s.setValue(o.get(k,{'size':36,'tracking':0,'leading':120}.get(k,100))*(self.w if k in ('x','w') else self.h if k in ('y','h') else 1))
        self.align.setCurrentIndex(['left','center','right'].index(o.get('align','left')));self.visible.setChecked(o.get('visible',True));self.spins['size'].setEnabled(o['key'] not in ('photo','logo','qr'));self.spins['opacity'].setEnabled(o['key']!='qr');self.busy=False
    def properties(self,*_):
        if self.busy or self.idx<0:return
        self.snapshot();o=self.arr[self.idx];v={k:s.value() for k,s in self.spins.items()};w=max(.04,min(1,v['w']/self.w));h=max(.04,min(1,v['h']/self.h));o.update(x=min(1-w,v['x']/self.w),y=min(1-h,v['y']/self.h),w=w,h=h,size=max(10,v['size']),opacity=min(100,v['opacity']),visible=self.visible.isChecked(),align=['left','center','right'][self.align.currentIndex()],tracking=v['tracking'],leading=v['leading']);self.sync();self.canvas.update()
    def layer(self,d):
        i=self.idx;j=i+d
        if 0<=j<len(self.arr):self.snapshot();self.arr[i],self.arr[j]=self.arr[j],self.arr[i];self.populate(j)
    def color(self):
        c=QColorDialog.getColor(parent=self)
        if c.isValid():self.snapshot();self.arr[self.idx]['color']=c.name();self.canvas.update()

    def add_text(self):
        if len(self.arr)>=40:return
        t,ok=QInputDialog.getMultiLineText(self,self.t('Текст','Text'),self.t('Введите текст','Enter text'))
        if ok and t.strip():
            self.snapshot();self.arr.append(dict(key='custom',text=t[:2000],x=.1,y=.1,w=.5,h=.2,size=36));self.populate(len(self.arr)-1)
    def edit_text(self):
        if self.idx<0 or self.arr[self.idx]['key']!='custom':return
        t,ok=QInputDialog.getMultiLineText(self,self.t('Текст','Text'),self.t('Введите текст','Enter text'),self.arr[self.idx].get('text',''))
        if ok:self.snapshot();self.arr[self.idx]['text']=t[:2000];self.canvas.update()
    def delete_text(self):
        if self.idx>=0 and self.arr[self.idx]['key']=='custom' and len(self.arr)>1:self.snapshot();self.arr.pop(self.idx);self.populate(self.idx)
    def choose_font(self):
        if self.idx<0 or self.arr[self.idx]['key'] in ('qr','photo','logo'):return
        from fontpicker import FontPicker
        o=self.arr[self.idx]; v=self.c['values']; sample={'name':' '.join(v[:3]),'job':v[4],'org':v[3],'contacts':v[5],'backText':self.c.get('backText',''),'custom':o.get('text','')}.get(o['key'],'')
        original=copy.deepcopy(o);dlg=FontPicker(self,o.get('fontFile',''),o.get('fontIndex',0),sample.splitlines()[0] if sample else '',self.en)
        def preview(item):
            if item:
                path,face=item.data(Qt.UserRole);o['fontFile']=Path(path).name;o['fontIndex']=face;self.canvas.repaint()
        dlg.list.currentItemChanged.connect(lambda item,_:preview(item))
        accepted=dlg.exec()==QDialog.Accepted
        o.clear();o.update(original)
        if accepted and dlg.choice:self.snapshot();o['fontFile'],o['fontIndex']=dlg.choice
        self.canvas.update()
    def align_objects(self):
        dlg=QDialog(self);dlg.setWindowTitle(self.t('Выравнивание объектов','Align objects'));l=QVBoxLayout(dlg);lst=QListWidget();l.addWidget(lst)
        for i,o in enumerate(self.arr):
            it=QListWidgetItem(NAMES[o['key']][int(self.en)]);it.setFlags(it.flags()|Qt.ItemIsUserCheckable);it.setCheckState(Qt.Checked if i==self.idx else Qt.Unchecked);lst.addItem(it)
        mode=QComboBox();mode.addItems([self.t('Левый край','Left edge'),self.t('Центр X','Horizontal center'),self.t('Правый край','Right edge'),self.t('Верх','Top'),self.t('Центр Y','Vertical center'),self.t('Низ','Bottom')]);l.addWidget(mode);ref=QCheckBox(self.t('Относительно визитки','Relative to card'));ref.setChecked(True);l.addWidget(ref);box=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel);l.addWidget(box);box.accepted.connect(dlg.accept);box.rejected.connect(dlg.reject)
        if dlg.exec()!=QDialog.Accepted:return
        selected=[self.arr[i] for i in range(lst.count()) if lst.item(i).checkState()==Qt.Checked]
        if not selected:return
        self.snapshot();m=mode.currentIndex();axis='x' if m<3 else 'y';dim='w' if m<3 else 'h';factor=(m%3)/2
        lo=0 if ref.isChecked() else min(o[axis] for o in selected);hi=1 if ref.isChecked() else max(o[axis]+o[dim] for o in selected)
        for o in selected:o[axis]=max(0,min(1-o[dim],lo+(hi-lo)*factor-o[dim]*factor))
        self.sync();self.canvas.update()

