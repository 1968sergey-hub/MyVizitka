"""Visual font selector; previews use the same Pillow font as exported cards."""
from functools import lru_cache
from pathlib import Path
import os, io
from PIL import Image, ImageDraw, ImageFont
from PySide6.QtCore import Qt, QSize, QSettings
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QDialogButtonBox, QPushButton, QCheckBox,
    QStyledItemDelegate, QStyle, QAbstractItemView)
from fontsource import font_entries, open_font

@lru_cache(maxsize=256)
def specimen(path, index, sample, light):
    im=Image.new('RGBA',(580,44),(0,0,0,0)); d=ImageDraw.Draw(im)
    f=open_font(path, index, 26)
    while f.size>10 and d.textlength(sample,font=f)>570:
        f=open_font(path,index,f.size-1)
    d.text((3,22),sample,font=f,anchor='lm',fill='#222222' if light else '#f1dfbb')
    b=io.BytesIO(); im.save(b,format='PNG'); p=QPixmap(); p.loadFromData(b.getvalue()); return p

class FontDelegate(QStyledItemDelegate):
    def __init__(self, dialog): super().__init__(dialog); self.dialog=dialog
    def sizeHint(self,option,index): return QSize(420,65)
    def paint(self,p,option,index):
        p.save(); r=option.rect
        selected=bool(option.state & QStyle.StateFlag.State_Selected)
        p.fillRect(r,QColor('#514936' if selected else '#222d3a'))
        p.setPen(QColor('#ddd4c6')); p.drawText(r.adjusted(9,3,-8,-39),Qt.AlignmentFlag.AlignVCenter,index.data())
        path,face=index.data(Qt.ItemDataRole.UserRole)
        try:
            pix=specimen(path,face,self.dialog.sample.text()[:100] or 'Aa Бб 123',False)
            p.setClipRect(r); p.drawPixmap(r.x()+9,r.y()+24,pix)
        except (OSError,ValueError): pass
        p.restore()

class FontPicker(QDialog):
    def __init__(self,parent,current='',face=0,sample='',english=False):
        super().__init__(parent); self.en=english; self.setWindowTitle(self.t('Шрифты Windows','Windows fonts')); self.resize(690,650)
        self.settings=QSettings('MyVizitka','DesktopFonts'); self.favorites=set(self.settings.value('favorites',[],type=list)); self.recent=list(self.settings.value('recent',[],type=list)); self.entries=font_entries(); self.choice=None
        layout=QVBoxLayout(self); self.search=QLineEdit(); self.search.setPlaceholderText(self.t('Поиск по названию или начертанию','Search family or style')); layout.addWidget(self.search)
        layout.addWidget(QLabel(self.t('Текст образца','Sample text'))); self.sample=QLineEdit(sample[:100] or self.t('Моя визитка Aa Бб 123','My business card Aa 123')); self.sample.setMaxLength(100); layout.addWidget(self.sample)
        row=QHBoxLayout(); layout.addLayout(row); self.only=QCheckBox(self.t('Только избранные','Favorites only')); row.addWidget(self.only); star=QPushButton(self.t('★ В избранное / убрать','★ Toggle favorite')); row.addWidget(star); star.clicked.connect(self.toggle)
        self.list=QListWidget(); self.list.setUniformItemSizes(True); self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel); self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.list.setItemDelegate(FontDelegate(self)); layout.addWidget(self.list,1)
        self.info=QLabel(self.t('Образцы отрисованы тем же шрифтом, что и экспорт.','Samples use the same font as export.')); self.info.setWordWrap(True); layout.addWidget(self.info)
        self.box=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); layout.addWidget(self.box); self.box.accepted.connect(self.accept); self.box.rejected.connect(self.reject); self.list.itemDoubleClicked.connect(lambda _:self.accept()); self.list.currentItemChanged.connect(lambda *_:self.box.button(QDialogButtonBox.StandardButton.Ok).setEnabled(self.list.currentItem() is not None)); self.search.textChanged.connect(self.populate); self.only.toggled.connect(self.populate); self.sample.textChanged.connect(lambda _:self.list.viewport().update()); self.populate();
        for i in range(self.list.count()):
            item=self.list.item(i); path,n=item.data(Qt.ItemDataRole.UserRole)
            if Path(path).name.casefold()==current.casefold() and n==face: self.list.setCurrentItem(item); break
    def t(self,a,b):return b if self.en else a
    @staticmethod
    def key(path,face):return Path(path).name+'#'+str(face)
    def populate(self,*_):
        prev=self.list.currentItem(); old=prev.data(Qt.ItemDataRole.UserRole) if prev else None; self.list.clear(); q=self.search.text().casefold().strip()
        for path,face,family,style in sorted(self.entries,key=lambda e:(self.key(e[0],e[1]) not in self.favorites,self.key(e[0],e[1]) not in self.recent,e[2].casefold(),e[3].casefold())):
            k=self.key(path,face)
            if (self.only.isChecked() and k not in self.favorites) or q not in (family+' '+style+' '+Path(path).name).casefold():continue
            item=QListWidgetItem(('★ ' if k in self.favorites else '')+family+' — '+style); item.setData(Qt.ItemDataRole.UserRole,(path,face)); self.list.addItem(item)
            if old and tuple(old)==(path,face):self.list.setCurrentItem(item)
        if self.list.currentItem() is None and self.list.count():self.list.setCurrentRow(0)
        self.box.button(QDialogButtonBox.StandardButton.Ok).setEnabled(self.list.currentItem() is not None)
    def toggle(self):
        item=self.list.currentItem()
        if not item:return
        k=self.key(*item.data(Qt.ItemDataRole.UserRole)); self.favorites.symmetric_difference_update({k}); self.settings.setValue('favorites',sorted(self.favorites)); self.populate()
    def accept(self):
        item=self.list.currentItem()
        if not item:return
        path,face=item.data(Qt.ItemDataRole.UserRole); self.choice=(Path(path).name,face); k=self.key(path,face); self.recent=[k]+[x for x in self.recent if x!=k][:19]; self.settings.setValue('recent',self.recent); super().accept()
