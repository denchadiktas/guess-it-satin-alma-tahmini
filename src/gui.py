"""Guess it! masaüstü arayüzü. Tahminler yalnızca src.model üzerinden yapılır."""
import json
import queue
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
import pandas as pd
from PIL import Image

from src.data import FEATURES, LABELS, CATEGORIES
from src.model import predict

ROOT = Path(__file__).resolve().parent.parent
THEME = 'dark'
LIGHT = {
    '#0D0B19':'#F8F5FA', '#191629':'#FFFFFF', '#F2EDFA':'#30233F', '#A9A0BD':'#786B87', '#B68BFF':'#6841A4',
    '#241D39':'#F0E3F3', '#312A46':'#EFE9F1', '#302641':'#F3EAF5', '#443459':'#E8D9EC', '#8C59DF':'#8059BC',
    '#E3CEFF':'#6841A4', '#191128':'#FFFFFF', '#120F21':'#302044', '#EFC6FF':'#F2D6EE', '#9688AF':'#C7B2D6',
    '#302543':'#523970', '#C3B8D6':'#DFD1E9', '#292039':'#49305F', '#D9B9FA':'#EDD4F3', '#BDB0CE':'#E1D4EA',
    '#BDA3DC':'#89759D', '#48316A':'#66458A', '#C39AF8':'#9067B1', '#251B38':'#F7E9F1', '#B895DD':'#9879AC',
    '#B4A6C8':'#786A86', '#262138':'#F9F5FA', '#3C3052':'#EDE3F1', '#554267':'#E8DBF1', '#3A304D':'#EAE2EE',
    '#201B30':'#FDFBFD', '#302640':'#FAF4FA', '#241E34':'#FAF6FB', '#D4A8FF':'#9874B6', '#B9ABCA':'#746281',
    '#B49ACD':'#9478A5', '#D5A8EE':'#9B70A9', '#E4A7F6':'#9B70A9', '#C5B4D3':'#806E8C', '#453651':'#EAD9E9',
    '#D391FF':'#8C5AC2', '#B299BD':'#A489A8', '#483850':'#EBD6E8', '#BDA8C9':'#8E7899', '#BEA7C8':'#8E729C',
    '#2A233A':'#F3EEF5', '#4D3D65':'#EFE3F4', '#584670':'#C6B1D8', '#8766AC':'#9874B6',
}

def C(color):
    return LIGHT.get(color,color) if THEME == 'light' else color

def set_palette():
    global BG, CARD, INK, MUTED, GREEN, MINT, BORDER
    BG=C('#0D0B19'); CARD=C('#191629'); INK=C('#F2EDFA'); MUTED=C('#A9A0BD')
    GREEN=C('#B68BFF'); MINT=C('#241D39'); BORDER=C('#312A46')

set_palette()
VALUES = {
    'Month': {'Feb':'Şubat', 'Mar':'Mart', 'May':'Mayıs', 'Oct':'Ekim', 'June':'Haziran', 'Jul':'Temmuz', 'Aug':'Ağustos', 'Nov':'Kasım', 'Sep':'Eylül', 'Dec':'Aralık'},
    'VisitorType': {'Returning_Visitor':'Geri dönen ziyaretçi', 'New_Visitor':'Yeni ziyaretçi', 'Other':'Diğer'},
    'Weekend': {'False':'Hayır', 'True':'Evet'},
}
DEFAULTS = {'Administrative':'0','Administrative_Duration':'0','Informational':'0','Informational_Duration':'0','ProductRelated':'25','ProductRelated_Duration':'1080','BounceRates':'0.02','ExitRates':'0.04','PageValues':'0','SpecialDay':'0','Month':'Nov','OperatingSystems':'2','Browser':'2','Region':'1','TrafficType':'2','VisitorType':'Returning_Visitor','Weekend':'False'}
PRIMARY = ['ProductRelated','ProductRelated_Duration','BounceRates','ExitRates','Month','VisitorType']


def shown(name, value):
    return VALUES.get(name, {}).get(str(value), str(value))


def raw(name, value):
    return next((key for key, text in VALUES.get(name, {}).items() if text == value), value)


def label(parent, text, size=13, color=None, bold=False, **kwargs):
    if color is None: color=INK
    return ctk.CTkLabel(parent, text=text, text_color=color, font=ctk.CTkFont(family='Helvetica', size=size, weight='bold' if bold else 'normal'), **kwargs)


def card(parent, color=None, **kwargs):
    if color is None: color=CARD
    return ctk.CTkFrame(parent, fg_color=color, corner_radius=18, **kwargs)


def button(parent, text, command, secondary=False, **kwargs):
    height=kwargs.pop('height',42)
    return ctk.CTkButton(parent, text=text, command=command, height=height, corner_radius=11, font=ctk.CTkFont(family='Helvetica',size=13,weight='bold'), fg_color=C('#302641') if secondary else GREEN, hover_color=C('#443459') if secondary else C('#8C59DF'), text_color=C('#E3CEFF') if secondary else C('#191128'), **kwargs)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode('dark')
        self.title('Guess it! — Satın Alma Tahmini')
        self.geometry('1440x900'); self.minsize(1120, 740); self.configure(fg_color=BG)
        self.vars={key:tk.StringVar(value=shown(key,val)) for key,val in DEFAULTS.items()}
        self.result=None; self.last_probability=None; self.page_buttons=[]; self.images=[]
        try: self.metrics=json.loads((ROOT/'results/metrics.json').read_text(encoding='utf-8'))
        except (OSError, ValueError): self.metrics={}
        self.threshold=tk.DoubleVar(value=self.metrics.get('esik',.5))
        self.fp_cost=tk.StringVar(value='1'); self.fn_cost=tk.StringVar(value='5')
        self.grid_columnconfigure(1,weight=1); self.grid_rowconfigure(0,weight=1)
        self.build_layout(0)

    def build_layout(self,index):
        self.configure(fg_color=BG)
        self.page_buttons=[]
        self.make_sidebar()
        self.content=ctk.CTkFrame(self,fg_color=BG,corner_radius=0)
        self.content.grid(row=0,column=1,sticky='nsew'); self.content.grid_columnconfigure(0,weight=1); self.content.grid_rowconfigure(1,weight=1)
        self.make_header()
        self.body=ctk.CTkFrame(self.content,fg_color=BG,corner_radius=0)
        self.body.grid(row=1,column=0,sticky='nsew',padx=34,pady=(0,24)); self.body.grid_columnconfigure(0,weight=1); self.body.grid_rowconfigure(0,weight=1)
        self.show_page(index)

    def _clear_widget_traces(self, widget):
        """Remove variable callbacks before Tk destroys child widget commands.

        Tk destroys descendants internally, without invoking each CustomTkinter
        object's Python destroy method. A stale callback otherwise calls a dead
        Entry after navigating away and editing the same StringVar.
        """
        for child in widget.winfo_children():
            self._clear_widget_traces(child)
        for var_name, callback_name in [('_textvariable', '_textvariable_callback_name')]:
            variable = getattr(widget, var_name, None)
            callback = getattr(widget, callback_name, None)
            if isinstance(variable, tk.Variable) and callback:
                try:
                    variable.trace_remove('write', callback)
                except (tk.TclError, ValueError):
                    pass

    def toggle_theme(self):
        global THEME
        index=self.current_page
        THEME = 'light' if THEME == 'dark' else 'dark'
        set_palette()
        ctk.set_appearance_mode(THEME)
        for widget in self.winfo_children():
            self._clear_widget_traces(widget)
            widget.destroy()
        self.build_layout(index)

    def make_sidebar(self):
        side=ctk.CTkFrame(self,fg_color=C('#120F21'),corner_radius=0,width=238)
        side.grid(row=0,column=0,sticky='ns'); side.grid_propagate(False)
        logo=ctk.CTkFrame(side,fg_color='transparent'); logo.pack(fill='x',padx=22,pady=(27,4))
        label(logo,'✦',size=30,color=C('#EFC6FF'),bold=True).pack(side='left',padx=(0,10))
        label(logo,'Guess it!',size=25,color='white',bold=True).pack(side='left')
        label(side,'PURCHASE INTELLIGENCE',size=10,color=C('#9688AF'),bold=True).pack(anchor='w',padx=25,pady=(0,32))
        label(side,'ÇALIŞMA ALANI',size=10,color=C('#9688AF'),bold=True).pack(anchor='w',padx=25,pady=(0,10))
        entries=[('◉','Genel Bakış'),('▤','Toplu Analiz'),('▦','Model Performansı'),('◎','Karar Eşiği'),('▥','Veri Analizi'),('ⓘ','Proje Hakkında')]
        for i,(icon,title) in enumerate(entries):
            b=ctk.CTkButton(side,text=f'{icon}   {title}',anchor='w',height=44,corner_radius=10,font=ctk.CTkFont(family='Helvetica',size=13,weight='bold'),fg_color='transparent',hover_color=C('#302543'),text_color=C('#C3B8D6'),command=lambda n=i:self.show_page(n))
            b.pack(fill='x',padx=13,pady=3); self.page_buttons.append(b)
        foot=ctk.CTkFrame(side,fg_color=C('#292039'),corner_radius=14); foot.pack(side='bottom',fill='x',padx=14,pady=20)
        label(foot,'●  MODEL HAZIR',size=10,color=C('#D9B9FA'),bold=True).pack(anchor='w',padx=14,pady=(13,3))
        label(foot,'Yerel ve çevrimdışı çalışır',size=11,color=C('#BDB0CE')).pack(anchor='w',padx=14,pady=(0,13))

    def make_header(self):
        header=ctk.CTkFrame(self.content,fg_color='transparent',height=74); header.grid(row=0,column=0,sticky='ew',padx=34); header.grid_propagate(False)
        label(header,'✦  GUESS IT!    /    INTELLIGENCE STUDIO',size=10,color=C('#BDA3DC'),bold=True).pack(side='left')
        button(header,'?  Nasıl kullanılır',self.help,secondary=True,width=146,height=35).pack(side='right')
        button(header,'☀' if THEME=='dark' else '☾',self.toggle_theme,secondary=True,width=38,height=35).pack(side='right',padx=(0,10))

    def show_page(self,index):
        self.current_page=index
        for child in self.body.winfo_children():
            self._clear_widget_traces(child)
            child.destroy()
        for i,b in enumerate(self.page_buttons): b.configure(fg_color=C('#48316A') if i==index else 'transparent',text_color='white' if i==index else C('#C3B8D6'))
        [self.overview,self.batch,self.performance,self.cost_page,self.data_page,self.about][index]()

    def heading(self,kicker,title,description):
        header=ctk.CTkFrame(self.body,fg_color='transparent'); header.pack(fill='x',pady=(4,21))
        label(header,kicker.upper(),size=10,color=C('#C39AF8'),bold=True).pack(anchor='w')
        label(header,title,size=27,bold=True).pack(anchor='w',pady=(5,3))
        label(header,description,size=13,color=MUTED).pack(anchor='w')

    def overview(self):
        self.heading('01 / Tekli analiz','Bir tahminle başla','Ziyaret davranışını incele, satın alma ihtimalini keşfet.')
        area=ctk.CTkFrame(self.body,fg_color='transparent'); area.pack(fill='both',expand=True); area.grid_columnconfigure(0,weight=3,uniform='columns'); area.grid_columnconfigure(1,weight=2,uniform='columns'); area.grid_rowconfigure(0,weight=1)
        form=card(area); form.grid(row=0,column=0,sticky='nsew',padx=(0,10))
        result=card(area,color=C('#251B38')); result.grid(row=0,column=1,sticky='nsew',padx=(10,0))
        top=ctk.CTkFrame(form,fg_color='transparent'); top.pack(fill='x',padx=28,pady=(25,4))
        label(top,'OTURUM BİLGİLERİ',size=10,color=C('#B895DD'),bold=True).pack(anchor='w')
        label(top,'Oturumu tanımla',size=21,bold=True).pack(anchor='w',pady=(5,3))
        label(top,'Bilgileri gir ya da hazır bir örnekle başla.',size=12,color=MUTED).pack(anchor='w')
        fields=ctk.CTkFrame(form,fg_color='transparent'); fields.pack(fill='x',padx=28,pady=(21,0)); fields.grid_columnconfigure((0,1),weight=1)
        descriptions={'ProductRelated':'Ziyaret edilen ürün sayfası','ProductRelated_Duration':'Ürün sayfalarında geçen süre (sn)','BounceRates':'Hemen çıkma oranı (0–1)','ExitRates':'Çıkış oranı (0–1)','Month':'Ziyaret ayı','VisitorType':'Ziyaretçi türü'}
        for i,col in enumerate(PRIMARY):
            cell=ctk.CTkFrame(fields,fg_color='transparent'); cell.grid(row=i//2,column=i%2,sticky='ew',padx=(0,14) if i%2==0 else (7,0),pady=(0,15))
            label(cell,descriptions[col],size=11,color=C('#B4A6C8'),bold=True).pack(anchor='w',pady=(0,6))
            if col in CATEGORIES:
                widget=ctk.CTkOptionMenu(cell,variable=self.vars[col],values=[shown(col,v) for v in CATEGORIES[col]],height=40,corner_radius=9,fg_color=C('#262138'),button_color=C('#3C3052'),button_hover_color=C('#554267'),text_color=INK,dropdown_fg_color=C('#262138'),dropdown_text_color=INK)
            else:
                widget=ctk.CTkEntry(cell,textvariable=self.vars[col],height=40,corner_radius=9,border_color=C('#3A304D'),fg_color=C('#201B30'),text_color=INK)
            widget.pack(fill='x')
        foot=ctk.CTkFrame(form,fg_color='transparent'); foot.pack(fill='x',padx=28,pady=(2,0))
        button(foot,'Analiz et   →',self.analyze,width=135).pack(side='left')
        button(foot,'Örnek oturum',self.example,secondary=True,width=135).pack(side='left',padx=9)
        ctk.CTkButton(form,text='Diğer oturum bilgilerini düzenle  ↗',command=self.advanced,fg_color='transparent',hover_color=C('#302640'),text_color=GREEN,anchor='w',font=ctk.CTkFont(size=12,weight='bold')).pack(anchor='w',padx=24,pady=(10,0))
        label(form,'Diğer alanlar örnek değerlerle doludur ve tahmine katılır.',size=11,color=MUTED,wraplength=480,justify='left').pack(anchor='w',padx=30,pady=(0,12))
        guide=ctk.CTkFrame(form,fg_color=C('#241E34'),corner_radius=13)
        guide.pack(fill='x',padx=28,pady=(5,18))
        label(guide,'✦  NASIL ÇALIŞIR?',size=10,color=C('#D4A8FF'),bold=True).pack(anchor='w',padx=15,pady=(11,2))
        label(guide,'01  Bilgileri gir    →    02  Analiz et    →    03  Sonucu incele',size=11,color=C('#B9ABCA'),wraplength=450,justify='left').pack(anchor='w',padx=15,pady=(0,11))
        result_head=ctk.CTkFrame(result,fg_color='transparent'); result_head.pack(fill='x',padx=28,pady=(25,0))
        label(result_head,'TAHMİN SONUCU',size=10,color=C('#B49ACD'),bold=True).pack(side='left')
        label(result_head,'✦  AI INSIGHT',size=10,color=C('#E4A7F6'),bold=True).pack(side='right')
        self.prob_label=label(result,'—',size=58,color=GREEN,bold=True); self.prob_label.pack(anchor='w',padx=25,pady=(12,0))
        self.decision_label=label(result,'Analiz edilmeyi bekliyor',size=17,color=INK,bold=True,wraplength=300,justify='left'); self.decision_label.pack(anchor='w',padx=28,pady=(0,8))
        self.explanation=label(result,'Örnek oturum seçerek modelin tahminini görebilirsin.',size=12,color=C('#C5B4D3'),wraplength=300,justify='left'); self.explanation.pack(anchor='w',padx=28)
        self.prob_bar=ctk.CTkProgressBar(result,height=8,corner_radius=5,fg_color=C('#453651'),progress_color=C('#D391FF')); self.prob_bar.pack(fill='x',padx=28,pady=(19,0)); self.prob_bar.set(0)
        progress_labels=ctk.CTkFrame(result,fg_color='transparent'); progress_labels.pack(fill='x',padx=28,pady=(5,0))
        label(progress_labels,'%0',size=10,color=C('#B299BD')).pack(side='left'); label(progress_labels,'%100',size=10,color=C('#B299BD')).pack(side='right')
        line=ctk.CTkFrame(result,fg_color=C('#483850'),height=1); line.pack(fill='x',padx=28,pady=22)
        h=ctk.CTkFrame(result,fg_color='transparent'); h.pack(fill='x',padx=28)
        label(h,'Karar eşiği',size=13,bold=True).pack(side='left'); self.threshold_label=label(h,'',size=14,color=GREEN,bold=True); self.threshold_label.pack(side='right')
        self.slider=ctk.CTkSlider(result,from_=0,to=1,variable=self.threshold,progress_color=GREEN,button_color=GREEN,button_hover_color=C('#8C59DF'),command=lambda _:self.refresh_result()); self.slider.pack(fill='x',padx=28,pady=(13,8))
        label(result,'Tahmin bu değere ulaşırsa satın alma beklenir.',size=11,color=C('#BDA8C9'),wraplength=310,justify='left').pack(anchor='w',padx=28)
        self.warning=label(result,'Tahmin kesin bir sonuç değildir.',size=11,color=C('#BEA7C8'),wraplength=300,justify='left'); self.warning.pack(anchor='w',padx=28,pady=(22,20))
        self.refresh_result()

    def refresh_result(self):
        if not hasattr(self,'threshold_label') or not self.threshold_label.winfo_exists(): return
        t=self.threshold.get(); self.threshold_label.configure(text=f'%{t*100:.1f}')
        if self.last_probability is None:return
        p=self.last_probability; positive=p>=t; band='Düşük' if p<.3 else 'Orta' if p<.7 else 'Yüksek'
        self.prob_label.configure(text=f'%{p*100:.1f}'); self.prob_bar.set(p)
        self.decision_label.configure(text='Satın alma bekleniyor' if positive else 'Satın alma beklenmiyor')
        self.explanation.configure(text=f'Olasılık bandı: {band}. Tahmin, %{t*100:.1f} karar eşiğinin '+('üzerinde.' if positive else 'altında.'))
        self.warning.configure(text='Eşiğe yakın: manuel kontrol önerilir.' if abs(p-t)<.1 else 'Tahmin kesin bir sonuç değildir.')

    def analyze(self):
        try:
            row={key:raw(key,var.get()) for key,var in self.vars.items()}
            self.last_probability=float(predict(pd.DataFrame([row]),self.threshold.get()).iloc[0].satin_alma_olasiligi)
            self.refresh_result()
        except Exception as e: messagebox.showerror('Bilgileri kontrol et',str(e),parent=self)

    def example(self):
        try:
            row=pd.read_csv(ROOT/'data/ornek_girdi.csv').iloc[0]
            for key in FEATURES:
                if key in row:self.vars[key].set(shown(key,row[key]))
            self.analyze()
        except Exception as e:messagebox.showerror('Örnek açılamadı',str(e),parent=self)

    def advanced(self):
        win=ctk.CTkToplevel(self); win.title('Diğer oturum bilgileri'); win.geometry('670x680'); win.transient(self)
        label(win,'Diğer oturum bilgileri',size=22,bold=True).pack(anchor='w',padx=25,pady=(23,4))
        label(win,'Bu değerler de tahminde kullanılır.',size=12,color=MUTED).pack(anchor='w',padx=25)
        frame=ctk.CTkScrollableFrame(win,fg_color='transparent',scrollbar_button_color=C('#584670'),scrollbar_button_hover_color=C('#8766AC')); frame.pack(fill='both',expand=True,padx=20,pady=15); frame.grid_columnconfigure((0,1),weight=1)
        for i,col in enumerate(c for c in FEATURES if c not in PRIMARY and c!='PageValues'):
            cell=ctk.CTkFrame(frame,fg_color='transparent'); cell.grid(row=i//2,column=i%2,sticky='ew',padx=6,pady=8)
            label(cell,LABELS[col],size=11,color=MUTED).pack(anchor='w',pady=(0,4))
            widget=ctk.CTkOptionMenu(cell,variable=self.vars[col],values=[shown(col,v) for v in CATEGORIES[col]],fg_color=C('#302640'),button_color=C('#554267'),text_color=INK) if col in CATEGORIES else ctk.CTkEntry(cell,textvariable=self.vars[col])
            widget.pack(fill='x')
        button(win,'Tamam',win.destroy,width=100).pack(anchor='e',padx=26,pady=16)

    def make_table(self,parent,columns,headings,widths,height=12):
        style=ttk.Style(self); style.theme_use('clam')
        style.layout('Pusula.Treeview', [('Treeview.treearea', {'sticky':'nswe'})])
        style.configure('Pusula.Treeview',background=C('#191629'),fieldbackground=C('#191629'),foreground=INK,rowheight=34,borderwidth=0,font=('Helvetica',11))
        style.configure('Pusula.Treeview.Heading',background=C('#2A233A'),foreground=C('#B4A6C8'),relief='flat',font=('Helvetica',10,'bold'))
        style.map('Pusula.Treeview',background=[('selected',C('#4D3D65'))],foreground=[('selected',INK)])
        holder=ctk.CTkFrame(parent,fg_color=C('#191629')); holder.pack(fill='both',expand=True,padx=20,pady=(5,20))
        tree=ttk.Treeview(holder,columns=columns,show='headings',height=height,style='Pusula.Treeview')
        sy=ctk.CTkScrollbar(holder,orientation='vertical',command=tree.yview,width=12,corner_radius=6,fg_color='transparent',button_color=C('#584670'),button_hover_color=C('#8766AC'))
        sx=ctk.CTkScrollbar(holder,orientation='horizontal',command=tree.xview,height=12,corner_radius=6,fg_color='transparent',button_color=C('#584670'),button_hover_color=C('#8766AC'))
        tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        for col,title,width in zip(columns,headings,widths): tree.heading(col,text=title,anchor='w'); tree.column(col,width=width,minwidth=80,anchor='w')
        tree.grid(row=0,column=0,sticky='nsew'); sy.grid(row=0,column=1,sticky='ns'); sx.grid(row=1,column=0,sticky='ew'); holder.grid_columnconfigure(0,weight=1); holder.grid_rowconfigure(0,weight=1)
        return tree

    def batch(self):
        self.heading('02 / Toplu analiz','Birden fazla oturumu incele','Bir CSV dosyası yükle, tüm oturumları puanla ve sonuçları kaydet.')
        panel=card(self.body); panel.pack(fill='both',expand=True)
        toolbar=ctk.CTkFrame(panel,fg_color='transparent'); toolbar.pack(fill='x',padx=25,pady=(23,8))
        button(toolbar,'CSV dosyası seç',self.pick_csv,width=150).pack(side='left')
        button(toolbar,'Örnek veriyi dene',lambda:self.process_csv(ROOT/'data/ornek_girdi.csv'),secondary=True,width=150).pack(side='left',padx=8)
        button(toolbar,'Sonuçları kaydet',self.save_csv,secondary=True,width=150).pack(side='right')
        self.batch_summary=label(panel,'Henüz analiz yapılmadı. Örnek veri 100 oturum içerir.',size=12,color=MUTED); self.batch_summary.pack(anchor='w',padx=26,pady=(8,14))
        self.batch_tree=self.make_table(panel,['prob','decision','band','review','pages','duration'],['Olasılık','Karar','Olasılık bandı','Manuel kontrol','Ürün sayfası','Süre (sn)'],[100,230,130,150,150,120])
        if self.result is not None:self.show_batch(self.result)

    def pick_csv(self):
        path=filedialog.askopenfilename(parent=self,filetypes=[('CSV dosyaları','*.csv')])
        if path:self.process_csv(path)

    def process_csv(self,path):
        self.batch_summary.configure(text='Oturumlar analiz ediliyor…')
        messages=queue.Queue(); threshold=self.threshold.get()
        def work():
            try:messages.put(('ok',predict(pd.read_csv(path),threshold).sort_values('satin_alma_olasiligi',ascending=False)))
            except Exception as exc:messages.put(('error',str(exc)))
        def poll():
            if not self.winfo_exists():return
            try:kind,value=messages.get_nowait()
            except queue.Empty:self.after(100,poll);return
            if kind=='ok':
                self.result=value
                if hasattr(self,'batch_tree') and self.batch_tree.winfo_exists():self.show_batch(value)
            else:
                if hasattr(self,'batch_summary') and self.batch_summary.winfo_exists():self.batch_summary.configure(text='Dosya analiz edilemedi.')
                messagebox.showerror('Dosya hatası',value,parent=self)
        threading.Thread(target=work,daemon=True).start();self.after(100,poll)

    def show_batch(self,out):
        self.batch_tree.delete(*self.batch_tree.get_children())
        for _,r in out.head(500).iterrows():
            self.batch_tree.insert('','end',values=(f"%{r['satin_alma_olasiligi']*100:.1f}",r['karar'],r['olasilik_bandi'],r['manuel_kontrol'],r.get('ProductRelated',''),r.get('ProductRelated_Duration','')))
        count=int((out.karar=='Satın alma bekleniyor').sum())
        self.batch_summary.configure(text=f'{len(out)} oturum analiz edildi  ·  {count} oturumda satın alma bekleniyor  ·  Tüm satırlar kaydedilir')

    def save_csv(self):
        if self.result is None:messagebox.showwarning('Sonuç yok','Önce bir dosya analiz et.',parent=self);return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',filetypes=[('CSV dosyaları','*.csv')])
        if path:
            try:self.result.to_csv(path,index=False,encoding='utf-8-sig');self.batch_summary.configure(text=f'{len(self.result)} sonuç kaydedildi.')
            except Exception as e:messagebox.showerror('Kayıt hatası',str(e),parent=self)

    def performance(self):
        self.heading('03 / Model performansı','Modelin kararlarını anla','Seçilen modelin test sonuçları, olasılık güvenilirliği ve yöntem karşılaştırması.')
        m=self.metrics
        if not m:label(self.body,'Sonuç bulunamadı. Önce python train.py çalıştır.').pack();return
        chosen=m['test'][m['secili_model']]; tn,fp=chosen['confusion_matrix'][0];fn,tp=chosen['confusion_matrix'][1]
        page=ctk.CTkScrollableFrame(self.body,fg_color='transparent',corner_radius=0,scrollbar_button_color=C('#584670'),scrollbar_button_hover_color=C('#8766AC'))
        page.pack(fill='both',expand=True)
        header=card(page,color=C('#251B38'));header.pack(fill='x',pady=(0,14))
        label(header,'SEÇİLEN MODEL  /  TEST KÜMESİ',size=10,color=GREEN,bold=True).pack(anchor='w',padx=24,pady=(18,3))
        label(header,m['secili_model'],size=19,bold=True).pack(anchor='w',padx=24)
        label(header,f"Eğitim: {m['egitim_tarihi']}  ·  Test: {m['bolmeler']['test']} oturum  ·  Değerlendirme eşiği: %{m['esik']*100:.1f}",size=12,color=MUTED).pack(anchor='w',padx=24,pady=(4,17))
        summary=ctk.CTkFrame(page,fg_color='transparent');summary.pack(fill='x',pady=(0,14));summary.grid_columnconfigure((0,1,2,3),weight=1)
        entries=[('DOĞRU YAKALANAN',str(tp),'Satın aldı; model bekledi'),('KAÇIRILAN',str(fn),'Satın aldı; model beklemedi'),('YANLIŞ ALARM',str(fp),'Satın almadı; model bekledi'),('DOĞRU RED',str(tn),'Satın almadı; model beklemedi')]
        for i,(title,value,detail) in enumerate(entries):
            box=card(summary);box.grid(row=0,column=i,sticky='ew',padx=(0,8) if i<3 else 0)
            label(box,title,size=10,color=MUTED,bold=True).pack(anchor='w',padx=16,pady=(14,2));label(box,value,size=24,color=GREEN,bold=True).pack(anchor='w',padx=16);label(box,detail,size=10,color=MUTED,wraplength=180,justify='left').pack(anchor='w',padx=16,pady=(0,14))
        matrix=card(page);matrix.pack(fill='x',pady=(0,14))
        label(matrix,'Karışıklık matrisi',size=17,bold=True).pack(anchor='w',padx=24,pady=(20,4))
        label(matrix,f'{tp+fn} gerçek satın almanın {tp} tanesi yakalandı; {fn} tanesi kaçırıldı. Ayrıca {fp} satın alma olmayan oturum için yanlış alarm verildi.',size=12,color=MUTED,wraplength=900,justify='left').pack(anchor='w',padx=24,pady=(0,13))
        grid=ctk.CTkFrame(matrix,fg_color='transparent');grid.pack(fill='x',padx=24,pady=(0,20));grid.grid_columnconfigure((1,2),weight=1)
        for col,text in [(1,'Tahmin: satın alma yok'),(2,'Tahmin: satın alma var')]:label(grid,text,size=11,color=MUTED,bold=True).grid(row=0,column=col,pady=(0,5))
        for row,text in [(1,'Gerçek: satın alma yok'),(2,'Gerçek: satın alma var')]:label(grid,text,size=11,color=MUTED,bold=True).grid(row=row,column=0,sticky='w',padx=(0,14))
        for r,c,value,caption in [(1,1,tn,'Doğru red'),(1,2,fp,'Yanlış alarm'),(2,1,fn,'Kaçırılan'),(2,2,tp,'Doğru yakalanan')]:
            tile=ctk.CTkFrame(grid,fg_color=C('#241E34'),corner_radius=10);tile.grid(row=r,column=c,sticky='ew',padx=4,pady=4)
            label(tile,f'{value}   ·   {caption}',size=13,color=GREEN if r==c else INK,bold=True).pack(padx=10,pady=11)
        comparison=card(page);comparison.pack(fill='x',pady=(0,14))
        label(comparison,'PageValues karşılaştırması',size=17,bold=True).pack(anchor='w',padx=24,pady=(20,4))
        algorithm=m['secili_model'].split(' | ')[0];without=m['test'][m['secili_model']];with_key=algorithm+' | PageValues var';with_value=m['test'].get(with_key)
        if with_value:
            label(comparison,f"Aynı algoritma ({algorithm}) · test PR-AUC:  PageValues yok {without['pr_auc']:.3f}    /    PageValues var {with_value['pr_auc']:.3f}",size=13,color=GREEN,bold=True,wraplength=900,justify='left').pack(anchor='w',padx=24,pady=(4,7))
        label(comparison,'PR-AUC daha yüksek olduğunda satın almayla sonuçlanan oturumları sıralama başarısı genellikle daha iyidir. Bu test sonucu model seçmek için kullanılmadı. Seçilen model kalibre edilmiş olabilir; PageValues içeren karşılaştırma modeli kalibrasyonsuzdur. PageValues tahmin anında bilinmeyebilir.',size=11,color=MUTED,wraplength=900,justify='left').pack(anchor='w',padx=24,pady=(0,20))
        calibration=card(page);calibration.pack(fill='x',pady=(0,14))
        label(calibration,'Tahmin yüzdeleri ne kadar güvenilir?',size=17,bold=True).pack(anchor='w',padx=24,pady=(20,4))
        cal=m['kalibrasyon'];used=cal['kalibrasyon_kullanildi'];method='uygulandı' if used else 'uygulanmadı'
        label(calibration,f"Doğrulama Brier puanı: ham {cal['ham_brier_dogrulama']:.4f}  ·  kalibre {cal['kalibre_brier_dogrulama']:.4f}  ·  Kalibrasyon {method}.",size=12,color=GREEN,bold=True,wraplength=900,justify='left').pack(anchor='w',padx=24,pady=(0,5))
        label(calibration,'Brier puanında daha düşük değer daha iyidir. İdeal çizgiye yakın noktalar, tahmin yüzdelerinin gözlenen oranlara daha yakın olduğunu gösterir. Grafik doğrulama kümesinden üretilmiştir.',size=11,color=MUTED,wraplength=900,justify='left').pack(anchor='w',padx=24,pady=(0,10))
        try:
            img=Image.open(ROOT/'results/kalibrasyon.png');img.thumbnail((500,300));picture=ctk.CTkImage(light_image=img,dark_image=img,size=img.size);self.images.append(picture)
            ctk.CTkLabel(calibration,text='',image=picture).pack(anchor='w',padx=24,pady=(0,20))
        except (OSError,ValueError):label(calibration,'Kalibrasyon grafiği bulunamadı.',size=11,color=MUTED).pack(anchor='w',padx=24,pady=(0,20))
        panel=card(page);panel.pack(fill='x',pady=(0,15))
        label(panel,'Tüm yöntemlerin test sonuçları',size=17,bold=True).pack(anchor='w',padx=24,pady=(20,4))
        label(panel,'Precision: satın alma beklentilerinin doğruluğu. Recall: gerçek satın almaları yakalama oranı. Seçilen model kendi eşiğinde, diğerleri 0,50 eşiğinde gösterilir; precision ve recall eşiğe bağlıdır.',size=11,color=MUTED,wraplength=900,justify='left').pack(anchor='w',padx=24,pady=(0,8))
        table=self.make_table(panel,['model','roc','pr','precision','recall','brier'],['Yöntem','ROC-AUC','PR-AUC','Precision','Recall','Brier'],[340,100,100,100,100,100],height=8)
        for name,v in m['test'].items():table.insert('','end',values=(name,*[f"{v[k]:.3f}" for k in ['roc_auc','pr_auc','precision','recall','brier']]))

    def show_plot(self,filename,title):
        try:
            win=ctk.CTkToplevel(self);win.title(title);win.geometry('660x550');win.transient(self)
            img=Image.open(ROOT/'results'/filename);img.thumbnail((600,480));picture=ctk.CTkImage(light_image=img,size=img.size);self.images.append(picture)
            label(win,title,size=19,bold=True).pack(pady=(18,4));ctk.CTkLabel(win,text='',image=picture).pack(pady=10)
        except Exception as e:messagebox.showerror('Grafik açılamadı',str(e),parent=self)

    def cost_page(self):
        self.heading('04 / Karar eşiği','Hataların maliyetini belirle','Hangi hata daha önemliyse puanını artır; sistem uygun karar eşiğini önersin.')
        panel=card(self.body);panel.pack(fill='x')
        label(panel,'Karar ayarları',size=19,bold=True).pack(anchor='w',padx=28,pady=(25,5))
        label(panel,'Bunlar gerçek para değil, örnek maliyet puanlarıdır.',size=12,color=MUTED).pack(anchor='w',padx=28)
        row=ctk.CTkFrame(panel,fg_color='transparent');row.pack(fill='x',padx=28,pady=22)
        for var,title,desc in [(self.fp_cost,'Yanlış alarm','Satın alma beklenir, ancak gerçekleşmez.'),(self.fn_cost,'Kaçırılan satış','Satın alma beklenmez, ancak gerçekleşir.')]:
            box=card(row,color=C('#241E34'));box.pack(side='left',fill='x',expand=True,padx=(0,12))
            label(box,title,size=14,bold=True).pack(anchor='w',padx=16,pady=(14,3));label(box,desc,size=11,color=MUTED,wraplength=320).pack(anchor='w',padx=16)
            ctk.CTkEntry(box,textvariable=var,width=100,height=38).pack(anchor='w',padx=16,pady=13)
        self.cost_output=label(panel,'Öneriyi görmek için maliyetleri hesapla.',size=13,color=GREEN,bold=True,wraplength=860,justify='left');self.cost_output.pack(anchor='w',padx=28,pady=(0,14))
        button(panel,'Eşiği hesapla ve uygula',self.calculate_cost,width=200).pack(anchor='w',padx=28,pady=(0,12))
        label(panel,'Eşik doğrulama verisinden seçilir; test verisi eşik ayarında kullanılmaz.',size=11,color=MUTED).pack(anchor='w',padx=28,pady=(0,24))

    def calculate_cost(self):
        try:
            a=float(self.fp_cost.get());b=float(self.fn_cost.get())
            if not (0<=a<1e9 and 0<=b<1e9) or a+b==0:raise ValueError('Maliyetler pozitif veya sıfır olmalı; ikisi birlikte sıfır olamaz.')
            table=pd.read_csv(ROOT/'results/dogrulama_esik.csv');costs=a*table.fp+b*table.fn;best=table.loc[costs.idxmin()];self.threshold.set(float(best.threshold))
            self.cost_output.configure(text=f"Önerilen eşik: %{best.threshold*100:.1f}  ·  Yanlış alarm: {int(best.fp)}  ·  Kaçırılan satış: {int(best.fn)}  ·  Toplam maliyet: {costs.min():.1f} puan\nEşik tekli analiz için uygulandı.")
        except Exception as e:messagebox.showerror('Maliyet hatası',str(e),parent=self)

    def data_page(self):
        self.heading('05 / Veri analizi','Verinin arkasındaki hikâye','Modeli eğitmek için kullanılan açık veri setini ve değişkenleri tanı.')
        if not self.metrics:label(self.body,'Veri sonuçları bulunamadı.').pack();return
        m=self.metrics;total=m['satir_sayisi'];positive=int(m['sinif_sayilari']['1'])
        row=ctk.CTkFrame(self.body,fg_color='transparent');row.pack(fill='x',pady=(0,15));row.grid_columnconfigure((0,1,2),weight=1)
        for i,(name,value,detail) in enumerate([('TOPLAM OTURUM',f'{total:,}'.replace(',','.'),'Veri setindeki ziyaretler'),('SATIN ALMA',f'%{positive/total*100:.1f}',f'{positive:,} oturum'.replace(',','.')),('ÖZNİTELİK','17','Modele sunulan girdi alanı')]):
            box=card(row);box.grid(row=0,column=i,sticky='ew',padx=(0,10) if i<2 else 0)
            label(box,name,size=10,color=MUTED,bold=True).pack(anchor='w',padx=20,pady=(17,2));label(box,value,size=27,color=GREEN,bold=True).pack(anchor='w',padx=20);label(box,detail,size=11,color=MUTED).pack(anchor='w',padx=20,pady=(0,16))
        panel=card(self.body);panel.pack(fill='both',expand=True)
        label(panel,'Model hangi alanlara duyarlı?',size=18,bold=True).pack(anchor='w',padx=26,pady=(24,5))
        label(panel,'Permütasyon önemi, bir alan karıştırıldığında test PR-AUC değerinin ne kadar değiştiğini ölçer.',size=12,color=MUTED,wraplength=900).pack(anchor='w',padx=26,pady=(0,15))
        try:
            importance=pd.read_csv(ROOT/'results/ozellik_onemi.csv').head(5)
            for _,r in importance.iterrows():
                name=str(r.iloc[0]);value=float(r.iloc[1]);label(panel,f"{LABELS.get(name,name)}     {value:+.4f}",size=13).pack(anchor='w',padx=28,pady=4)
        except Exception:pass
        label(panel,'PageValues modelin sonucunu etkileyebilir; tahmin sırasında erişilebilirliği ayrıca değerlendirilmelidir.',size=12,color=MUTED,wraplength=850,justify='left').pack(anchor='w',padx=26,pady=18)
        button(panel,'Özellik grafiğini göster',lambda:self.show_plot('ozellik_onemi.png','Özellik önemleri'),secondary=True,width=190).pack(anchor='w',padx=26,pady=(0,20))

    def about(self):
        self.heading('06 / Proje hakkında','Guess it! hakkında','Bu çalışmanın kapsamı, veri kaynağı ve sınırları.')
        panel=card(self.body);panel.pack(fill='both',expand=True)
        for title,body in [('PROJE','Guess it!, bir e-ticaret oturumunun satın almayla sonuçlanma olasılığını tahmin eden eğitim amaçlı bir karar destek uygulamasıdır.'),('VERİ KAYNAĞI','UCI Online Shoppers Purchasing Intention Dataset — Sakar ve Kastro (2018). Lisans: CC BY 4.0. DOI: 10.24432/C5F88Q.'),('SINIRLILIKLAR','Tahminler tek bir açık veri setine dayanır. Başka bir sitede aynı başarı beklenemez. Oturum sonu bilgilerinin tahmin anında mevcut olup olmadığı ayrıca değerlendirilmelidir.'),('ÇALIŞMA BİÇİMİ','Model yerel olarak yüklenir; sonuçlar kesin karar değildir ve otomatik pazarlama yapılmaz.')]:
            label(panel,title,size=10,color=C('#B895DD'),bold=True).pack(anchor='w',padx=27,pady=(19,3));label(panel,body,size=13,color=INK,wraplength=900,justify='left').pack(anchor='w',padx=27)

    def help(self):
        messagebox.showinfo('Nasıl kullanılır?', '1. Genel Bakış bölümünde Örnek oturum seç ve sonucu incele.\n\n2. Bilgileri değiştirip yeniden analiz et; diğer bilgilerin de tahmine katıldığını unutma.\n\n3. Toplu Analiz bölümünde CSV yükle veya örnek veriyi dene.\n\n4. Model Performansı ve Karar Eşiği bölümleriyle sonuçları incele.',parent=self)


def main():
    App().mainloop()
