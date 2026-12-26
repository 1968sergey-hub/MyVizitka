from PySide6.QtWidgets import *
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QPixmap,QPainter,QPageSize,QPageLayout
from PySide6.QtPrintSupport import QPrinter,QPrintDialog
from PySide6.QtCore import QSizeF,QMarginsF
from printstudio import *
from pathlib import Path
class PrintStudio(QDialog):
    def __init__(self,parent,c,w,h,en):
        super().__init__(parent);self.c=c;self.w=w;self.h=h;self.en=en;self.setWindowTitle(self.t('Профессиональная печать','Professional print'));self.setWindowFlag(Qt.WindowMaximizeButtonHint,True);self.setSizeGripEnabled(True)
        root=QHBoxLayout(self)
        panel=QWidget(); panel_layout=QVBoxLayout(panel); root.addWidget(panel,0)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);scroll.setMinimumHeight(100);panel_layout.addWidget(scroll,1)
        settings=QWidget();left=QVBoxLayout(settings);scroll.setWidget(settings);form=QFormLayout();form.setRowWrapPolicy(QFormLayout.WrapLongRows);form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow);left.addLayout(form);self.controls={}
        panel.setMinimumWidth(420);panel.setMaximumWidth(540)
        def combo(key,label,items):
            a=QComboBox();a.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);a.setMinimumContentsLength(18);a.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed);a.addItems(items);a.setToolTip(a.currentText());a.currentTextChanged.connect(a.setToolTip);form.addRow(label,a);self.controls[key]=a;return a
        def num(key,label,value,lo,hi):
            a=QDoubleSpinBox();a.setRange(lo,hi);a.setDecimals(1);a.setValue(value);a.setSuffix(' mm');form.addRow(label,a);self.controls[key]=a;return a
        def check(key,label,value):
            a=QCheckBox(label);a.setChecked(value);left.addWidget(a);self.controls[key]=a;return a
        self.paper=combo('paper',self.t('Бумага','Paper'),['A4','A3','A5',self.t('Свой формат','Custom')]); self.orient=combo('orientation',self.t('Ориентация','Orientation'),[self.t('Книжная','Portrait'),self.t('Альбомная','Landscape')]);num('pw',self.t('Ширина бумаги','Paper width'),210,50,500);num('ph',self.t('Высота бумаги','Paper height'),297,50,500)
        num('margin',self.t('Поля (минимум)','Minimum margin'),8,0,50);num('gap',self.t('Интервал','Gap'),8,0,30);num('bleed',self.t('Вылеты','Bleed'),2,0,5);num('safe',self.t('Безопасная зона','Safe zone'),3,0,15);num('dx',self.t('Сдвиг оборота X','Back offset X'),0,-10,10);num('dy',self.t('Сдвиг оборота Y','Back offset Y'),0,-10,10)
        self.duplex=combo('duplex',self.t('Печать','Printing'),[self.t('По длинной стороне','Duplex: long edge'),self.t('По короткой стороне','Duplex: short edge'),self.t('Только лицевая','Front only')]); self.count=QSpinBox();self.count.setRange(0,100);self.count.setSpecialValueText(self.t('Максимум','Maximum'));form.addRow(self.t('Экземпляров на листе','Copies per sheet'),self.count)
        check('marks',self.t('Метки реза','Crop marks'),True);check('mono',self.t('Чёрно-белый макет','Black and white'),False);check('guides',self.t('Направляющие (только просмотр)','Guides (preview only)'),True);check('back',self.t('Показать оборот','Show back'),False)
        left.addStretch();self.info=QLabel();self.info.setWordWrap(True);panel_layout.addWidget(self.info)
        actions=QGridLayout();panel_layout.addLayout(actions)
        for i,(a,b,fn) in enumerate([('PDF','PDF',self.pdf),('PNG 300 DPI','PNG 300 DPI',self.png),('Печать…','Print…',self.print_pages),('Закрыть','Close',self.close)]):
            q=QPushButton(self.t(a,b));q.clicked.connect(fn);actions.addWidget(q,i//2,i%2)
        self.preview=QLabel();self.preview.setMinimumSize(160,160);self.preview.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored);self.preview.setAlignment(Qt.AlignCenter);root.addWidget(self.preview,1)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
        for a in list(self.controls.values())+[self.count]:
            signal=a.currentIndexChanged if isinstance(a,QComboBox) else a.toggled if isinstance(a,QCheckBox) else a.valueChanged;signal.connect(lambda *_:self.timer.start(150))
        screen=parent.screen() if parent else QApplication.primaryScreen()
        area=screen.availableGeometry()
        self.resize(min(1080,max(400,area.width()-40)),min(790,max(300,area.height()-70)))
        self.move(area.center()-self.rect().center())
        self.paper.setFocus(Qt.OtherFocusReason)
        self.refresh()
        QTimer.singleShot(0,lambda:scroll.verticalScrollBar().setValue(0))
    def t(self,a,b):return b if self.en else a
    def sheet(self):
        a=self.controls;v=lambda k:a[k].value();ch=lambda k:a[k].isChecked();idx=self.paper.currentIndex();pw,ph=[(210,297),(297,420),(148,210),(v('pw'),v('ph'))][idx]
        a['pw'].setEnabled(idx==3);a['ph'].setEnabled(idx==3)
        if self.orient.currentIndex():pw,ph=max(pw,ph),min(pw,ph)
        else:pw,ph=min(pw,ph),max(pw,ph)
        return Sheet(pw,ph,self.w,self.h,v('margin'),v('gap'),v('bleed'),v('safe'),ch('marks'),['long','short','none'][self.duplex.currentIndex()],self.count.value(),ch('mono'),v('dx'),v('dy'))
    def refresh(self):
        try:
            s=self.sheet();n=len(s.positions());back=self.controls['back'].isChecked() and s.duplex!='none';im=sheet_image(self.c,s,back,85,self.controls['guides'].isChecked());b=io.BytesIO();im.save(b,format='PNG');p=QPixmap();p.loadFromData(b.getvalue());self.preview.setPixmap(p.scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation));self.info.setText(f'{n} × {s.w:g} × {s.h:g} mm | {s.pw:g} × {s.ph:g} mm\n'+self.t('Печатать в масштабе 100%. Вылеты продлевают край изображения.','Print at 100%. Bleed extends edge pixels.')+ ('\n'+self.t('Интервал слишком мал для меток реза.','Gap too small for crop marks.') if s.marks and s.gap<2*s.bleed+.5 else ''))
        except Exception as e:self.preview.clear();self.info.setText(str(e))
    def resizeEvent(self,e):
        super().resizeEvent(e)
        if hasattr(self,'timer'):self.timer.start(150)
    def action(self,fn):
        try:fn()
        except Exception as e:QMessageBox.warning(self,self.t('Ошибка','Error'),str(e))
    def pdf(self):
        def run():
            s=self.sheet();s.positions();s.positions(True) if s.duplex!='none' else None;p,_=QFileDialog.getSaveFileName(self,'PDF','vizitka-sheet.pdf','PDF (*.pdf)');
            if p:sheet_pdf(p,self.c,s)
        self.action(run)
    def png(self):
        def run():
            s=self.sheet();p,_=QFileDialog.getSaveFileName(self,'PNG','vizitka-sheet.png','PNG (*.png)')
            if p:sheet_image(self.c,s,self.controls['back'].isChecked() and s.duplex!='none').save(p,dpi=(300,300))
        self.action(run)
    def print_pages(self):
        def run():
            s=self.sheet();printer=QPrinter(QPrinter.HighResolution);printer.setPageSize(QPageSize(QSizeF(s.pw,s.ph),QPageSize.Millimeter));printer.setFullPage(True);printer.setDuplex({'long':QPrinter.DuplexLongSide,'short':QPrinter.DuplexShortSide,'none':QPrinter.DuplexNone}[s.duplex]);dlg=QPrintDialog(printer,self)
            if dlg.exec()!=QDialog.Accepted:return
            page=printer.pageLayout().fullRect(QPageLayout.Millimeter)
            if abs(page.width()-s.pw)>1 or abs(page.height()-s.ph)>1:raise ValueError(self.t('Размер бумаги принтера не совпадает с макетом. Используйте PDF.','Printer paper size differs. Use PDF.'))
            painter=QPainter()
            if not painter.begin(printer):raise RuntimeError('Printer unavailable')
            try:
                for i,back in enumerate([False] if s.duplex=='none' else [False,True]):
                    if i and not printer.newPage():raise RuntimeError('New page failed')
                    b=io.BytesIO();sheet_image(self.c,s,back).save(b,format='PNG');p=QPixmap();p.loadFromData(b.getvalue());painter.drawPixmap(printer.pageLayout().fullRectPixels(printer.resolution()),p)
            finally:painter.end()
        self.action(run)
