import sys, shutil, uuid, traceback
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtGui import QPixmap,QIcon,QAction
from PySide6.QtCore import Qt,QTimer,QSettings
from core import *
from designer import Editor
from helpcenter import show_help, VERSION
from printdialog import PrintStudio
from multimedia import Multimedia, Scanner
from exchange import parse_vcards, load_vcf, save_template, load_template, android_export
class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.cards=[new_card()]; self.active=0; self.english=False; self.back=False; self.loading=False; self.store=ROOT/'library.zip'
        self.setWindowIcon(QIcon(str(Path(__file__).with_name('icon.png')))); self.resize(1250,850)
        if self.store.exists():
            try: self.cards,self.active,self.english=read_backup(self.store)
            except Exception as e: QMessageBox.warning(self,'Архив',str(e)); self.store=ROOT/'library-recovery.zip'
        self.settings=QSettings('MyVizitka','Desktop07');self.build();self.apply_theme();geo=self.settings.value('geometry');
        if geo:self.restoreGeometry(geo)
        self.autotimer=QTimer(self);self.autotimer.timeout.connect(self.autosave);self.autotimer.start(60000)
        self.last_digest=None
    def tr2(self,a,b): return b if self.english else a
    def safe(self,fn):
        try: fn()
        except Exception as e: QMessageBox.warning(self,self.tr2('Ошибка','Error'),str(e))
    def build(self):
        self.loading=True; self.setWindowTitle('Моя визитка | Professional Desktop Edition '+VERSION); base=QWidget(); self.setCentralWidget(base); root=QVBoxLayout(base); head=QHBoxLayout(); root.addLayout(head)
        title=QLabel('MY VIZITKA  /  PROFESSIONAL DESKTOP'); title.setStyleSheet('font-size:19px;color:#d6b981;font-weight:bold'); head.addWidget(title); head.addStretch()
        def btn(layout,ru,en,fn):
            b=QPushButton(self.tr2(ru,en)); b.clicked.connect(lambda: self.safe(fn)); layout.addWidget(b); return b
        btn(head,'RU / EN','EN / RU',self.language); btn(head,'Сохранить','Save',self.save)
        split=QSplitter(); root.addWidget(split,1); side=QWidget(); sl=QVBoxLayout(side); split.addWidget(side); sl.addWidget(QLabel(self.tr2('МОИ ВИЗИТКИ','MY CARDS'))); self.search=QLineEdit(); self.search.setPlaceholderText(self.tr2('Поиск визиток','Search cards')); sl.addWidget(self.search); self.sort=QComboBox(); self.sort.addItems([self.tr2('По порядку','Original order'),self.tr2('По имени А–Я','Name A–Z'),self.tr2('По имени Я–А','Name Z–A')]); sl.addWidget(self.sort); self.list=QListWidget(); sl.addWidget(self.list,1); btn(sl,'Новая визитка','New card',self.add); btn(sl,'Удалить','Delete',self.delete); btn(sl,'Импорт ZIP','Import ZIP',self.imp); btn(sl,'Резервная копия','Backup ZIP',self.exp); self.list.currentRowChanged.connect(self.select); self.search.textChanged.connect(self.relist); self.sort.currentIndexChanged.connect(self.relist); btn(sl,'Дублировать','Duplicate',self.duplicate); btn(sl,'Обмен / шаблоны','Exchange / templates',self.exchange_menu)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); panel=QWidget(); form=QFormLayout(panel); scroll.setWidget(panel); split.addWidget(scroll); self.fields=[]; self.flags=[]
        for i,label in enumerate(EN if self.english else LABELS):
            row=QHBoxLayout(); e=QLineEdit(); ch=QCheckBox('QR'); row.addWidget(e,1); row.addWidget(ch); form.addRow(label,row); self.fields.append(e); self.flags.append(ch); e.textChanged.connect(self.changed); ch.toggled.connect(self.changed)
        self.style=QComboBox(); self.style.addItems(['Premium','Minimal','Business','Creative'] if self.english else [x[0] for x in STYLES]); form.addRow(self.tr2('Стиль','Style'),self.style); self.style.currentIndexChanged.connect(self.changed)
        self.note=QPlainTextEdit(); self.note.setMaximumHeight(90); form.addRow(self.tr2('Оборот','Back text'),self.note); self.note.textChanged.connect(self.changed)
        for key,ru,en in [('photo','Фото','Photo'),('logo','Логотип','Logo'),('background','Фон','Background')]:
            row=QHBoxLayout(); btn(row,ru,en,lambda k=key:self.pick(k)); btn(row,'Убрать','Remove',lambda k=key:self.remove(k)); form.addRow(row)
        view=QWidget(); vl=QVBoxLayout(view); split.addWidget(view); self.preview=QLabel(); self.preview.setAlignment(Qt.AlignCenter); self.preview.setMinimumSize(320,210); self.preview.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored); vl.addWidget(self.preview,1); buttons=QHBoxLayout(); vl.addLayout(buttons); btn(buttons,'Лицевая / оборот','Front / back',self.flip); btn(buttons,'Показать QR','Show QR',self.showqr); btn(buttons,'Конструктор','Designer',self.design)
        sizes=QHBoxLayout(); vl.addLayout(sizes); self.w=QDoubleSpinBox(); self.h=QDoubleSpinBox()
        for widget,value in [(self.w,90),(self.h,50)]: widget.setRange(30,150); widget.setValue(value); widget.setSuffix(' mm'); widget.valueChanged.connect(self.changed); sizes.addWidget(widget)
        btn(sizes,'85 × 55','85 × 55',lambda:(self.w.setValue(85),self.h.setValue(55))); btn(sizes,'90 × 50','90 × 50',lambda:(self.w.setValue(90),self.h.setValue(50)))
        btn(vl,'Профессиональная печать','Professional print',self.printstudio)
        media=QHBoxLayout(); vl.addLayout(media); btn(media,'Видео и анимация','Video and animation',self.multimedia); btn(media,'QR-сканер','QR scanner',self.scanner)
        exports=QGridLayout(); vl.addLayout(exports); 
        for i,(name,ext) in enumerate([('PNG 300 DPI','png'),('PDF × 2','pdf'),('QR SVG','svg'),('VCF','vcf'),('SVG макет','card-svg')]):
            b=QPushButton(name); b.clicked.connect(lambda _,k=ext:self.safe(lambda:self.export(k))); exports.addWidget(b,i//2,i%2)
        self.split=split;split.setSizes([210,380,660]);state=self.settings.value('split');
        if state:split.restoreState(state)
        self.make_menu(); self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.refresh); self.load(); self.loading=False; self.refresh()
    def c(self): return self.cards[self.active]
    def load(self):
        self.loading=True; self.relist(); c=self.c()
        for e,v in zip(self.fields,c['values']):e.setText(v)
        for ch,f in zip(self.flags,c.get('include',[True]*13)):ch.setChecked(f)
        self.style.setCurrentIndex(max(0,min(3,int(c.get('style',0))))); self.note.setPlainText(c.get('backText','')); self.w.setValue(c.get('desktopWidth',90)); self.h.setValue(c.get('desktopHeight',50)); self.loading=False
    def changed(self,*_):
        if self.loading:return
        c=self.c(); c.update(values=[e.text() for e in self.fields],include=[ch.isChecked() for ch in self.flags],style=self.style.currentIndex(),backText=self.note.toPlainText(),desktopWidth=self.w.value(),desktopHeight=self.h.value()); self.relist(); self.timer.start(250)
    def refresh(self):
        try:
            im=render(self.c(),self.w.value(),self.h.value(),self.back); b=io.BytesIO(); im.save(b,format='PNG'); p=QPixmap(); p.loadFromData(b.getvalue()); self.preview.setPixmap(p.scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
        except Exception as e:self.preview.setText(str(e))
    def select(self,i):
        if not self.loading and i>=0:self.active=int(self.list.item(i).data(Qt.UserRole)); self.load(); self.refresh()
    def add(self):self.append_contacts([new_card()])
    def delete(self):
        if QMessageBox.question(self,'Vizitka',self.tr2('Удалить визитку?','Delete card?'))!=QMessageBox.Yes:return
        self.cards.pop(self.active); self.cards=self.cards or [new_card()]; self.active=max(0,self.active-1); self.search.clear(); self.load(); self.refresh(); self.save()
    def language(self):self.english=not self.english; self.build()
    def flip(self):self.back=not self.back; self.refresh()
    def pick(self,key):
        path,_=QFileDialog.getOpenFileName(self,'Image','','Images (*.png *.jpg *.jpeg *.webp *.bmp)');
        if path:
            with Image.open(path) as im:im.verify()
            folder=ROOT/'media'; folder.mkdir(exist_ok=True); dst=folder/(uuid.uuid4().hex+Path(path).suffix); shutil.copyfile(path,dst); self.c()[key]=str(dst); self.refresh()
    def remove(self,key):self.c().pop(key,None); self.refresh()
    def save(self):write_backup(self.store,self.cards,self.active,self.english); self.statusBar().showMessage(self.tr2('Сохранено','Saved'),4000)
    def imp(self):
        p,_=QFileDialog.getOpenFileName(self,'ZIP','','ZIP (*.zip)');
        if p:
            cards,_,_=read_backup(p); self.append_contacts(cards)
    def exp(self):
        p,_=QFileDialog.getSaveFileName(self,'ZIP','vizitka-backup.zip','ZIP (*.zip)');
        if p:write_backup(p,self.cards,self.active,self.english)
    def design(self):
        dlg=Editor(self,self.c(),self.w.value(),self.h.value(),self.back,self.english)
        if dlg.exec()==QDialog.Accepted:
            self.c().setdefault('desktopLayout',{})['back' if self.back else 'front']=dlg.arr; self.refresh(); self.save()
    def multimedia(self):
        Multimedia(self,self.c(),self.w.value(),self.h.value(),self.english).exec(); self.save()
    def scanner(self):
        dlg=Scanner(self,self.english); dlg.exec()
        if dlg.text and 'BEGIN:VCARD' in dlg.text.upper():
            if QMessageBox.question(self,'QR',self.tr2('Создать визитку из QR?','Create card from QR?'))==QMessageBox.Yes:self.append_contacts(parse_vcards(dlg.text))
    def relist(self,*_):
        previous=self.loading; self.loading=True
        try:
            query=self.search.text().casefold().strip(); indices=[i for i,c in enumerate(self.cards) if query in ' '.join(c['values']).casefold()]
            if self.sort.currentIndex():indices.sort(key=lambda i:' '.join(self.cards[i]['values'][:3]).casefold(),reverse=self.sort.currentIndex()==2)
            self.list.clear()
            for i in indices:
                item=QListWidgetItem(' '.join(self.cards[i]['values'][:3]).strip() or self.tr2('Новая визитка','New card')); item.setData(Qt.UserRole,i); self.list.addItem(item)
                if i==self.active:self.list.setCurrentItem(item)
        finally:self.loading=previous
    def append_contacts(self,cards):
        if len(self.cards)+len(cards)>1000:raise ValueError('Maximum 1000 cards')
        self.cards.extend(cards); self.active=len(self.cards)-len(cards); self.search.clear(); self.load(); self.refresh(); self.save()
    def duplicate(self):self.append_contacts([copy.deepcopy(self.c())])
    def import_vcf(self):
        p,_=QFileDialog.getOpenFileName(self,'VCF','','vCard (*.vcf *.vcard)')
        if p:self.append_contacts(load_vcf(p))
    def export_android(self):
        p,_=QFileDialog.getSaveFileName(self,'Android ZIP','vizitka-android.zip','ZIP (*.zip)')
        if p:
            if not p.lower().endswith('.zip'):p+='.zip'
            android_export(p,self.cards,self.active,self.english)
            QMessageBox.information(self,'Android',self.tr2('Архив готов. На смартфоне сначала сохраните резервную копию: восстановление заменяет все визитки. Свободный макет Windows не переносится.','Archive ready. Back up your phone first: restore replaces all cards. Windows free layout is not transferred.'))
    def template_out(self):
        p,_=QFileDialog.getSaveFileName(self,'Template','vizitka-template.json','JSON (*.json)')
        if p:save_template(p if p.lower().endswith('.json') else p+'.json',self.c())
    def template_in(self):
        p,_=QFileDialog.getOpenFileName(self,'Template','','JSON (*.json)')
        if p:self.cards[self.active]=load_template(p,self.c()); self.load(); self.refresh(); self.save()
    def exchange_menu(self):
        dlg=QDialog(self); dlg.setWindowTitle(self.tr2('Обмен и шаблоны','Exchange and templates')); layout=QVBoxLayout(dlg)
        for ru,en,fn in [('Импорт Android ZIP','Import Android ZIP',self.imp),('Экспорт ZIP для Android','Export Android ZIP',self.export_android),('Импорт контактов VCF','Import VCF contacts',self.import_vcf),('Сохранить шаблон дизайна','Save design template',self.template_out),('Применить шаблон дизайна','Apply design template',self.template_in)]:
            b=QPushButton(self.tr2(ru,en)); b.clicked.connect(lambda _,f=fn:self.safe(f)); layout.addWidget(b)
        note=QLabel(self.tr2('Шаблон не содержит контактов, медиа и произвольного текста. Android использует собственное оформление.','Templates omit contacts, media and custom text. Android uses its own layout.')); note.setWordWrap(True); layout.addWidget(note); b=QPushButton(self.tr2('Закрыть','Close')); b.clicked.connect(dlg.accept); layout.addWidget(b); dlg.exec()
    def printstudio(self):
        PrintStudio(self,self.c(),self.w.value(),self.h.value(),self.english).exec()
    def showqr(self):
        dlg=QDialog(self); dlg.setWindowTitle('QR'); l=QVBoxLayout(dlg); lab=QLabel(); b=io.BytesIO(); qr(self.c()).make_image().save(b,format='PNG'); p=QPixmap(); p.loadFromData(b.getvalue()); lab.setPixmap(p.scaled(440,440,Qt.KeepAspectRatio,Qt.FastTransformation)); l.addWidget(lab); dlg.exec()
    def export(self,ext):
        suffix='svg' if ext=='card-svg' else ext; p,_=QFileDialog.getSaveFileName(self,'Export','vizitka.'+suffix,suffix.upper()+' (*.'+suffix+')');
        if not p:return
        if ext=='png':render(self.c(),self.w.value(),self.h.value(),self.back).save(p,dpi=(300,300))
        elif ext=='pdf':export_pdf(p,self.c(),self.w.value(),self.h.value())
        elif ext=='card-svg':
            from svgexport import export_svg
            export_svg(p,self.c(),self.w.value(),self.h.value(),self.back)
        elif ext=='svg':qr(self.c()).make_image(image_factory=SvgPathImage).save(p)
        else:Path(p).write_bytes(vcard(self.c()).encode('utf-8'))
    def make_menu(self):
        bar=self.menuBar();bar.clear()
        for title,items in [(self.tr2('Файл','File'),[(self.tr2('Новая визитка','New card'),self.add,'Ctrl+N'),(self.tr2('Сохранить','Save'),self.save,'Ctrl+S'),('ZIP',self.exp,''),(self.tr2('Выход','Exit'),self.close,'')]),(self.tr2('Правка','Edit'),[(self.tr2('Конструктор','Designer'),self.design,'Ctrl+D'),(self.tr2('Дублировать','Duplicate'),self.duplicate,'')]),(self.tr2('Вид','View'),[(self.tr2('Сменить тему','Toggle theme'),self.toggle_theme,''),(self.tr2('Полноэкранный просмотр','Full screen preview'),self.full_preview,'F11')]),(self.tr2('Экспорт','Export'),[('PDF',lambda:self.export('pdf'),''),('SVG',lambda:self.export('card-svg'),''),('PNG',lambda:self.export('png'),''),(self.tr2('Печать','Print'),self.printstudio,'Ctrl+P')]),(self.tr2('Справка','Help'),[(self.tr2('Руководство','Guide'),self.guide,'F1'),(self.tr2('Горячие клавиши','Keyboard shortcuts'),lambda:show_help(self,self.english,1),''),(self.tr2('О программе','About'),lambda:show_help(self,self.english,2),'')])]:
            menu=bar.addMenu(title)
            for label,fn,key in items:
                action=menu.addAction(label);action.triggered.connect(lambda _,f=fn:self.safe(f))
                if key:action.setShortcut(key)
    def apply_theme(self):
        QApplication.instance().setStyleSheet(LIGHT if self.settings.value('theme','dark')=='light' else DARK)
    def toggle_theme(self):
        self.settings.setValue('theme','light' if self.settings.value('theme','dark')=='dark' else 'dark');self.apply_theme()
    def full_preview(self):
        dlg=QDialog(self);l=QVBoxLayout(dlg);lab=QLabel();lab.setAlignment(Qt.AlignCenter);l.addWidget(lab,1);im=render(self.c(),self.w.value(),self.h.value(),self.back);b=io.BytesIO();im.save(b,format='PNG');pix=QPixmap();pix.loadFromData(b.getvalue());screen=self.screen().availableGeometry();lab.setPixmap(pix.scaled(int(screen.width()*.92),int(screen.height()*.82),Qt.KeepAspectRatio,Qt.SmoothTransformation));btn=QPushButton(self.tr2('Закрыть (Esc)','Close (Esc)'));btn.clicked.connect(dlg.accept);l.addWidget(btn);dlg.showFullScreen();dlg.exec()
    def guide(self):
        show_help(self,self.english,0)
    def autosave(self):
        import hashlib, datetime
        try:
            digest=hashlib.sha256(json.dumps([self.cards,self.active,self.english],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            if digest==self.last_digest:return
            self.save();folder=ROOT/'automatic-backups';folder.mkdir(exist_ok=True);target=folder/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.zip');shutil.copyfile(self.store,target)
            for old in sorted(folder.glob('*.zip'),reverse=True)[5:]:old.unlink()
            self.last_digest=digest
        except Exception as e:self.statusBar().showMessage('Autosave: '+str(e),10000)
    def closeEvent(self,event):
        try:self.save();self.settings.setValue('geometry',self.saveGeometry());self.settings.setValue('split',self.split.saveState());event.accept()
        except Exception as e:QMessageBox.warning(self,'Save',str(e)); event.ignore()
DARK='QWidget{background:#151b24;color:#ede7da;font-size:13px} QLineEdit,QPlainTextEdit,QListWidget,QComboBox,QDoubleSpinBox{background:#222d3a;border:1px solid #495363;padding:5px;border-radius:4px} QPushButton{background:#293747;border:1px solid #76674b;border-radius:5px;padding:8px;color:#e5ca91} QPushButton:hover{background:#43536a} QListWidget::item:selected{background:#796b4d;color:white} QMenuBar::item:selected,QMenu::item:selected{background:#43536a;color:white} QMenuBar::item{padding:5px 10px} QMenu::item{padding:6px 24px}'
LIGHT='QWidget{background:#f4f3ef;color:#242830;font-size:13px} QLineEdit,QPlainTextEdit,QListWidget,QComboBox,QDoubleSpinBox{background:white;border:1px solid #b9b8b2;padding:5px;border-radius:4px} QPushButton{background:#e5e0d4;border:1px solid #a68f62;border-radius:5px;padding:8px;color:#332b20} QPushButton:hover{background:#d9cdb5} QListWidget::item:selected{background:#a58c59;color:white} QMenuBar::item:selected,QMenu::item:selected{background:#d9cdb5;color:#242830} QMenuBar::item{padding:5px 10px} QMenu::item{padding:6px 24px}'
if __name__=='__main__':
    app=QApplication(sys.argv); app.setStyle('Fusion'); window=Window(); window.show(); sys.exit(app.exec())
