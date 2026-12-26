import sqlite3, calendar, os
from datetime import datetime, date
from pathlib import Path
import csv
from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.checkbox import CheckBox
DB_NAME = "database.db"
def today_str():
    return datetime.now().strftime("%Y-%m-%d")
def pretty_date(dstr):
    try:
        d = datetime.strptime(dstr, "%Y-%m-%d").date()
        if d == date.today():
            return "Today - " + d.strftime("%b %d, %Y")
        return d.strftime("%A - %b %d, %Y")
    except Exception:
        return str(dstr)
def get_rows(table="transactions"):
    conn = sqlite3.connect(DB_NAME)
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM " + table)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
        return rows, cols
    except Exception:
        return [], []
    finally:
        conn.close()

def create_category_chart():
    # Light version: no image, Analytics screen shows text list instead
    rows, cols = get_rows("transactions")
    return len(rows) > 0

def create_monthly_trend():
    rows, cols = get_rows("transactions")
    return len(rows) > 0

def make_monthly_trend(rows):
    from collections import defaultdict
    d = defaultdict(float)
    for r in rows:
        try:
            d[str(r[4])[:7]] += float(r[1])
        except Exception:
            pass
    return dict(sorted(d.items()))

class CalendarPopup(Popup):
    def __init__(self, initial_date, on_pick, **kwargs):
        super().__init__(title="Pick a date - tap a day", size_hint=(0.96, 0.88), **kwargs)
        self.on_pick = on_pick
        try:
            d = datetime.strptime(initial_date, "%Y-%m-%d").date()
        except Exception:
            d = date.today()
        self.year, self.month = d.year, d.month
        self.build_ui()
    def build_ui(self):
        self.content = BoxLayout(orientation="vertical", spacing=6, padding=8)
        nav = BoxLayout(size_hint_y=None, height=52, spacing=8)
        prev_b = Button(text="< Prev", font_size=17)
        next_b = Button(text="Next >", font_size=17)
        self.month_label = Label(text="", font_size=20, bold=True)
        prev_b.bind(on_release=lambda x: self.change_month(-1))
        next_b.bind(on_release=lambda x: self.change_month(1))
        nav.add_widget(prev_b); nav.add_widget(self.month_label); nav.add_widget(next_b)
        self.content.add_widget(nav)
        hdr = GridLayout(cols=7, size_hint_y=None, height=30)
        for wd in ["Mo","Tu","We","Th","Fr","Sa","Su"]:
            hdr.add_widget(Label(text=wd, bold=True, font_size=15))
        self.content.add_widget(hdr)
        self.grid = GridLayout(cols=7, spacing=3)
        self.content.add_widget(self.grid)
        today_b = Button(text="Today", size_hint_y=None, height=48, font_size=17)
        today_b.bind(on_release=lambda x: self.pick(date.today()))
        self.content.add_widget(today_b)
        self.refresh()
    def change_month(self, delta):
        m = self.month + delta; y = self.year
        if m < 1: m, y = 12, y-1
        if m > 12: m, y = 1, y+1
        self.month, self.year = m, y
        self.refresh()
    def refresh(self):
        self.month_label.text = calendar.month_name[self.month] + " " + str(self.year)
        self.grid.clear_widgets()
        first_weekday, num_days = calendar.monthrange(self.year, self.month)
        for _ in range(first_weekday):
            self.grid.add_widget(Label(text=""))
        for day in range(1, num_days+1):
            b = Button(text=str(day), font_size=17)
            if date.today() == date(self.year, self.month, day):
                b.background_color = (0.2, 0.7, 0.6, 1)
            b.bind(on_release=lambda x, d=day: self.pick(date(self.year, self.month, d)))
            self.grid.add_widget(b)
    def pick(self, d):
        self.dismiss()
        self.on_pick(d.strftime("%Y-%m-%d"))

from kivy.properties import ListProperty
from kivy.factory import Factory
class RoundedButton(Button):
    bg = ListProperty([0.08,0.22,0.65,1])
    def __init__(self,**kw):
        super().__init__(**kw)
        self.background_normal=""; self.background_down=""; self.background_color=(0,0,0,0)
        self.bind(pos=self._draw,size=self._draw,bg=self._draw)
    def _draw(self,*a):
        from kivy.graphics import Color, RoundedRectangle
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bg)
            RoundedRectangle(pos=self.pos,size=self.size,radius=[18])
Factory.register("RoundedButton",cls=RoundedButton)
KV = """
<Label>:
    color: 1, 1, 1, 1
<Button>:
    background_normal: ""
    background_down: ""
    background_color: 0.08, 0.22, 0.65, 1
    color: 1, 1, 1, 1
    bold: True
<Spinner>:
    background_normal: ""
    background_color: 0.08, 0.22, 0.65, 1
    color: 1, 1, 1, 1
ScreenManager:
    DashboardScreen:
    AddLiveScreen:
    QuickNotesScreen:
    AddNoteScreen:
    AnalyticsScreen:
<DashboardScreen>:
    name: "dashboard"
    BoxLayout:
        orientation: "vertical"
        padding: 12
        spacing: 10
        BoxLayout:
            size_hint_y: None
            height: 44
            Label:
                text: "[b]Pocket Analytics[/b]"
                markup: True
                font_size: 22
                halign: "left"
                valign: "middle"
                text_size: self.size
            Label:
                text: "Your Money. Your Rules."
                font_size: 12
                halign: "right"
                valign: "middle"
                text_size: self.size
        RoundedButton:
            id: budget_home
            markup: True
            halign: "left"
            valign: "middle"
            text_size: self.width-24, None
            font_size: 16
            bg: 0.04, 0.14, 0.38, 1
            size_hint_y: None
            height: 104
            text: "This Month Budget\n[b][size=28]$0[/size][/b]   Health Score --\nSet budget in Analytics"
            on_release: app.go_tab("analytics")
        BoxLayout:
            size_hint_y: None
            height: 150
            spacing: 10
            RoundedButton:
                markup: True
                halign: "left"
                valign: "middle"
                text_size: self.width-24, None
                font_size: 15
                bg: 0.05, 0.72, 0.38, 1
                text: "[size=30][b]+[/b][/size]\n[b][size=20]Live Entry[/size][/b]\nMoney actually spent\n\n+ Add Expense"
                on_release: app.go_tab("live")
            RoundedButton:
                markup: True
                halign: "left"
                valign: "middle"
                text_size: self.width-24, None
                font_size: 15
                bg: 0.45, 0.16, 0.85, 1
                text: "[size=24][b]|||[/b][/size]\n[b][size=20]Analytics[/size][/b]\nMonthly budget\n& insights"
                on_release: app.go_tab("analytics")
        RoundedButton:
            markup: True
            halign: "left"
            text_size: self.width-24, None
            font_size: 15
            color: 0.08, 0.10, 0.20, 1
            bg: 1, 1, 1, 1
            size_hint_y: None
            height: 58
            text: "[b]Quick Notes[/b]                         >\n[size=12]Shopping reminders[/size]"
            on_release: app.go_tab("quicknotes")
        RoundedButton:
            markup: True
            halign: "left"
            text_size: self.width-24, None
            font_size: 15
            color: 0.08, 0.10, 0.20, 1
            bg: 1, 1, 1, 1
            size_hint_y: None
            height: 58
            text: "[b]Refund / Settlement Check[/b]      >\n[size=12]Track what's owed[/size]"
            on_release: app.show_refund_list()
        BoxLayout:
            size_hint_y: None
            height: 58
            spacing: 8
            RoundedButton:
                markup: True
                halign: "left"
                text_size: self.width-20, None
                font_size: 15
                color: 0.08, 0.10, 0.20, 1
                bg: 1, 1, 1, 1
                text: "[b]Import / Export CSV[/b]"
                on_release: app.show_more()
            RoundedButton:
                text: "Export"
                font_size: 14
                bg: 0.05, 0.45, 0.95, 1
                size_hint_x: None
                width: 82
                on_release: app.export_csv()
            RoundedButton:
                text: "Import"
                font_size: 14
                color: 0.08, 0.10, 0.20, 1
                bg: 0.92, 0.94, 0.98, 1
                size_hint_x: None
                width: 82
                on_release: app.open_file_manager()
        Label:
            id: monthly_expense
            text: "Total Spent (Live): $0"
            font_size: 16
            bold: True
            size_hint_y: None
            height: 26
        ScrollView:
            BoxLayout:
                id: transaction_list
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 6
<AddLiveScreen>:
    name: "addlive"
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: 14
            spacing: 10
            Label:
                text: "Live Recording"
                font_size: 24
                bold: True
                size_hint_y: None
                height: 36
            Label:
                text: "Money actually spent. Press Tab on keyboard to go to next box."
                font_size: 13
                size_hint_y: None
                height: 22
                text_size: self.width, None
            TextInput:
                id: item_name
                hint_text: "What did you buy? e.g. Milk, Shoes, Medicine"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            TextInput:
                id: amount
                hint_text: "Price per piece ($) - e.g. 25.50"
                on_text: app.update_total_label()
                input_filter: "float"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            TextInput:
                id: location_input
                hint_text: "Location / Store (optional) - e.g. Walmart, DMart, CVS"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            TextInput:
                id: quantity_input
                hint_text: "Number of pieces - e.g. 2"
                on_text: app.update_total_label()
                input_filter: "int"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "live")
            Label:
                id: total_label
                text: "Total: $0.00"
                font_size: 18
                bold: True
                size_hint_y: None
                height: 30
            Spinner:
                id: category
                text: "Food"
                values: ["Food", "Clothing", "Pharmacy", "Recreation", "Transport", "Shopping", "Housing", "Health", "Other"]
                font_size: 17
                size_hint_y: None
                height: 50
            Button:
                id: date_btn
                text: "Date: Today - tap to pick from calendar"
                font_size: 16
                size_hint_y: None
                height: 50
                on_release: app.open_calendar("live")
            BoxLayout:
                size_hint_y: None
                height: 40
                spacing: 8
                CheckBox:
                    id: refund_check
                    size_hint_x: None
                    width: 40
                Label:
                    text: "Keep for refund / settlement check"
                    font_size: 16
                    halign: "left"
                    valign: "middle"
                    text_size: self.size
            TextInput:
                id: note
                hint_text: "Note (optional) - store, why, receipt?"
                multiline: True
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 66
            Button:
                text: "Save Live Entry"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.save_live()
            Button:
                text: "Back"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.go_back()
<QuickNotesScreen>:
    name: "quicknotes"
    BoxLayout:
        orientation: "vertical"
        padding: 10
        spacing: 8
        Label:
            text: "Quick Notes"
            font_size: 26
            bold: True
            size_hint_y: None
            height: 38
        Label:
            text: "Before you go to store / market. Reminders only."
            font_size: 14
            size_hint_y: None
            height: 20
        Label:
            text: "Not counted in spending or Analytics."
            font_size: 14
            size_hint_y: None
            height: 20
        Label:
            id: notes_count
            text: "0 notes"
            font_size: 16
            size_hint_y: None
            height: 24
        ScrollView:
            BoxLayout:
                id: notes_list
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 6
        BoxLayout:
            size_hint_y: None
            height: 54
            spacing: 8
            Button:
                text: "+ New Quick Note"
                font_size: 17
                on_release: app.open_add_note()
            Button:
                text: "Back to Live"
                font_size: 17
                on_release: app.go_back()
<AddNoteScreen>:
    name: "addnote"
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: 14
            spacing: 10
            Label:
                text: "Quick Note - Reminder Only"
                font_size: 24
                bold: True
                size_hint_y: None
                height: 36
            TextInput:
                id: note_item
                hint_text: "What to buy? e.g. Rice 5kg, Notebook"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "note")
            TextInput:
                id: note_amount
                hint_text: "Expected price (optional, $)"
                input_filter: "float"
                multiline: False
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 50
                on_text_validate: app.focus_next(self, "note")
            Spinner:
                id: note_category
                text: "Food"
                values: ["Food", "Clothing", "Pharmacy", "Recreation", "Transport", "Shopping", "Housing", "Health", "Other"]
                font_size: 17
                size_hint_y: None
                height: 50
            Button:
                id: note_date_btn
                text: "Date: Today - tap to pick from calendar"
                font_size: 16
                size_hint_y: None
                height: 50
                on_release: app.open_calendar("note")
            TextInput:
                id: note_text
                hint_text: "Reminder - e.g. buy from store, check price"
                multiline: True
                write_tab: False
                font_size: 17
                size_hint_y: None
                height: 76
            Button:
                text: "Save Quick Note"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.save_note()
            Button:
                text: "Back"
                font_size: 18
                size_hint_y: None
                height: 54
                on_release: app.go_back()
<AnalyticsScreen>:
    name: "analytics"
    BoxLayout:
        orientation: "vertical"
        padding: 10
        spacing: 10
        Label:
            text: "Analytics"
            font_size: 24
            bold: True
            size_hint_y: None
            height: 36
        Label:
            text: "Live only. Quick Notes are NOT counted."
            font_size: 14
            size_hint_y: None
            height: 20
        ScrollView:
            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: 10
                Label:
                    id: score_label
                    text: "Score: --"
                    font_size: 19
                    bold: True
                    size_hint_y: None
                    height: 30
                Label:
                    text: "Monthly budget ($)"
                    font_size: 16
                    size_hint_y: None
                    height: 22
                BoxLayout:
                    orientation: "horizontal"
                    size_hint_y: None
                    height: 52
                    spacing: 8
                    TextInput:
                        id: budget_input
                        hint_text: "e.g. 500"
                        input_filter: "float"
                        multiline: False
                        font_size: 18
                    Button:
                        text: "Save Budget"
                        size_hint_x: None
                        width: 140
                        font_size: 16
                        on_release: app.save_budget()
                Label:
                    id: budget_label
                    text: ""
                    font_size: 17
                    bold: True
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None
                Label:
                    id: mean_label
                    text: ""
                    font_size: 16
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None
                Label:
                    id: limiter_label
                    text: ""
                    font_size: 18
                    bold: True
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None
                Label:
                    text: "Where did money go? This month"
                    font_size: 17
                    bold: True
                    size_hint_y: None
                    height: 26
                BoxLayout:
                    id: pie_box
                    orientation: "vertical"
                    size_hint_y: None
                    height: 300
                Label:
                    id: pie_legend
                    text: ""
                    font_size: 15
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None
                Label:
                    id: insights_label
                    text: ""
                    font_size: 16
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None
        Button:
            text: "Back to Live"
            font_size: 18
            size_hint_y: None
            height: 54
            on_release: app.go_back()
"""

from kivy.uix.widget import Widget
class PieChart(Widget):
    # data = [(label, value, (r,g,b)), ...]  drawn with Kivy canvas, no matplotlib
    def __init__(self, **kw):
        super().__init__(**kw); self.data=[]; self.bind(pos=self.draw, size=self.draw)
    def set_data(self, data): self.data=data; self.draw()
    def draw(self, *a):
        from kivy.graphics import Color, Ellipse
        self.canvas.clear()
        total=sum(v for _,v,_ in self.data)
        if total<=0: return
        d=min(self.width, self.height); x=self.x+(self.width-d)/2; y=self.y+(self.height-d)/2
        start=90
        with self.canvas:
            for label,val,col in self.data:
                sweep=360*val/total
                Color(*col,1)
                Ellipse(pos=(x,y), size=(d,d), angle_start=start, angle_end=start+sweep)
                start+=sweep

class DashboardScreen(Screen): pass
class AddLiveScreen(Screen): pass
class QuickNotesScreen(Screen): pass
class AddNoteScreen(Screen): pass
class AnalyticsScreen(Screen): pass
class TransactionTracker(App):
    collapsed_dates = set()
    live_date = today_str()
    note_date = today_str()
    editing_live_id = None
    editing_note_id = None
    def add_dollar_background(self, root):
        # Muted American flag: dark navy base + faded stripes + faint stars.
        # NOT bright. Opacity is very low so white text stays readable.
        try:
            from kivy.graphics import Color, Rectangle
            from kivy.uix.label import Label as _Lbl
            # Exact flyer background image if bg.png uploaded beside main.py
            if os.path.exists("bg.png"):
                from kivy.core.image import Image as CoreImage
                tex = CoreImage("bg.png").texture
                for scr in list(root.screens):
                    with scr.canvas.before:
                        Color(1,1,1,1)
                        rect = Rectangle(texture=tex, pos=(0,0), size=scr.size)
                    scr.bind(size=lambda w,v,r=rect: setattr(r,"size",v), pos=lambda w,v,r=rect: setattr(r,"pos",v))
                return
            for scr in list(root.screens):
                # Base: dark navy
                with scr.canvas.before:
                    Color(0.02, 0.08, 0.42, 1)
                    Rectangle(pos=(0, 0), size=(10000, 10000))
                    # 13 stripes, muted, very faint - alternate dark red / dark navy
                    for i in range(13):
                        y = i * 90
                        if i % 2 == 0:
                            Color(0.55, 0.10, 0.16, 0.18)
                        else:
                            Color(0.05, 0.16, 0.55, 0.25)
                        Rectangle(pos=(0, y), size=(10000, 45))
                    # Blue canton top-left, muted
                    Color(0.04, 0.12, 0.50, 0.45)
                    Rectangle(pos=(0, 10000 - 600), size=(4000, 600))
                # Faint stars in canton - small, spaced, low opacity
                stars = _Lbl(text="*  *  *  *  *\n*  *  *  *  *\n*  *  *  *  *", font_size=18, opacity=0.12, size_hint=(0.4, 0.12), pos_hint={'x': 0, 'top': 1}, halign='center', valign='middle', color=(1, 1, 1, 1))
                scr.add_widget(stars, index=len(scr.children))
                # Small flag tag bottom - subtle, not bright
                tag = _Lbl(text="* USA *", font_size=12, opacity=0.25, size_hint=(1, None), height=20, pos_hint={'x': 0, 'y': 0}, halign='center', color=(1, 1, 1, 1))
                scr.add_widget(tag, index=len(scr.children))
        except Exception as e:
            print("flag bg error", e)

    def go_tab(self, name):
        if name == "dashboard":
            self.load_live(); self.root.current = "dashboard"
        elif name == "live":
            self.open_add_live()
        elif name == "quicknotes":
            self.load_notes(); self.root.current = "quicknotes"
        elif name == "analytics":
            self.load_analytics(); self.root.current = "analytics"
        elif name == "more":
            self.show_more()
    def show_more(self):
        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        popup = Popup(title="More", content=content, size_hint=(0.88, 0.55))
        for label, fn in [("Import CSV", self.open_file_manager), ("Export CSV", self.export_csv), ("Refund List", self.show_refund_list)]:
            b = Button(text=label, font_size=18, size_hint_y=None, height=54)
            def make(f):
                def run(x):
                    popup.dismiss(); f()
                return run
            b.bind(on_release=make(fn)); content.add_widget(b)
        close = Button(text="Close", font_size=17, size_hint_y=None, height=50)
        close.bind(on_release=popup.dismiss); content.add_widget(close)
        popup.open()
    def add_tab_bars(self, root):
        # Flyer-style bottom tabs on every screen: Home | Live Entry | Notes | Analytics | More
        tabs = [("Home", "dashboard"), ("+ Live Entry", "live"), ("Notes", "quicknotes"), ("Analytics", "analytics"), ("... More", "more")]
        active_for = {"dashboard": "dashboard", "addlive": "live", "quicknotes": "quicknotes", "addnote": "quicknotes", "analytics": "analytics"}
        for scr in list(root.screens):
            if not scr.children:
                continue
            inner = scr.children[0]
            scr.remove_widget(inner)
            outer = BoxLayout(orientation="vertical")
            outer.add_widget(inner)
            bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=68, spacing=2, padding=4)
            # white bar like flyer phone
            try:
                from kivy.graphics import Color, Rectangle
                with bar.canvas.before:
                    Color(1, 1, 1, 1)
                    rect = Rectangle(pos=bar.pos, size=bar.size)
                bar.bind(pos=lambda w, v, r=rect: setattr(r, "pos", v), size=lambda w, v, r=rect: setattr(r, "size", v))
            except Exception:
                pass
            for label, name in tabs:
                is_active = active_for.get(scr.name) == name
                btn = Button(text=label, font_size=13, halign="center", valign="middle",
                             background_normal="", background_down="",
                             background_color=(0.92, 0.95, 1, 1) if is_active else (1, 1, 1, 1),
                             color=(0.05, 0.35, 0.95, 1) if is_active else (0.15, 0.15, 0.20, 1))
                if name == "live":
                    btn.color = (0.05, 0.62, 0.38, 1)
                if name == "analytics" and is_active:
                    btn.color = (0.42, 0.16, 0.58, 1)
                btn.bind(on_release=lambda x, n=name: self.go_tab(n))
                bar.add_widget(btn)
            outer.add_widget(bar)
            scr.add_widget(outer)
    def build(self):
        try:
            from kivy.core.window import Window
            Window.clearcolor = (0.02, 0.08, 0.42, 1)  # dark navy - flag base, white text stays readable
            Window.softinput_mode = 'below_target'
            Window.keyboard_anim_args = {'d': 0.2, 't': 'in_out_expo'}
        except Exception:
            pass
        self.init_db()
        root = Builder.load_string(KV)
        self.add_dollar_background(root)
        self.add_tab_bars(root)
        return root
    def on_start(self):
        self.load_live()
        self.load_notes()
    def show_message(self, title, text):
        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        lbl = Label(text=text, font_size=16, size_hint_y=None, height=120)
        lbl.text_size = (520, None)
        content.add_widget(lbl)
        btn = Button(text="OK", size_hint_y=None, height=48, font_size=17)
        content.add_widget(btn)
        popup = Popup(title=title, content=content, size_hint=(0.88, 0.48))
        btn.bind(on_release=popup.dismiss)
        popup.open()
    def init_db(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.cursor = self.conn.cursor()
        self.cursor.execute("CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, amount REAL NOT NULL DEFAULT 0, category TEXT, note TEXT, date TEXT, item_name TEXT, refund_check INTEGER DEFAULT 0, location TEXT, quantity INTEGER DEFAULT 1, unit_price REAL DEFAULT 0)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS quick_notes (id INTEGER PRIMARY KEY AUTOINCREMENT, item_name TEXT, expected_amount REAL DEFAULT 0, category TEXT, date TEXT, note TEXT, done INTEGER DEFAULT 0)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        self.conn.commit()
        # MIGRATION: old database.db from first version has no item_name / refund_check - add them so it does NOT crash
        cols = [r[1] for r in self.cursor.execute("PRAGMA table_info(transactions)")]
        if "item_name" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN item_name TEXT")
        if "refund_check" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN refund_check INTEGER DEFAULT 0")
        if "note" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN note TEXT")
        if "date" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN date TEXT")
        if "location" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN location TEXT")
        if "quantity" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN quantity INTEGER DEFAULT 1")
        if "unit_price" not in cols:
            self.cursor.execute("ALTER TABLE transactions ADD COLUMN unit_price REAL DEFAULT 0")
        self.conn.commit()
        try:
            qcols = [r[1] for r in self.cursor.execute("PRAGMA table_info(quick_notes)")]
            if "item_name" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN item_name TEXT")
            if "expected_amount" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN expected_amount REAL DEFAULT 0")
            if "category" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN category TEXT")
            if "date" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN date TEXT")
            if "note" not in qcols:
                self.cursor.execute("ALTER TABLE quick_notes ADD COLUMN note TEXT")
            self.conn.commit()
        except Exception:
            pass
    def focus_next(self, current, form):
        if form == "live":
            order = ["item_name", "amount", "location_input", "quantity_input", "note"]
            screen = self.root.get_screen("addlive")
        else:
            order = ["note_item", "note_amount", "note_text"]
            screen = self.root.get_screen("addnote")
        for i, name in enumerate(order):
            if screen.ids.get(name) is current:
                nxt = order[(i+1) % len(order)]
                screen.ids[nxt].focus = True
                return
        screen.ids[order[0]].focus = True
    def open_calendar(self, which):
        current = self.live_date if which == "live" else self.note_date
        def on_pick(dstr):
            if which == "live":
                self.live_date = dstr
                self.root.get_screen("addlive").ids.date_btn.text = "Date: " + dstr + " - tap to change"
            else:
                self.note_date = dstr
                self.root.get_screen("addnote").ids.note_date_btn.text = "Date: " + dstr + " - tap to change"
        CalendarPopup(current, on_pick).open()
    def update_total_label(self):
        try:
            s = self.root.get_screen("addlive")
            atxt = s.ids.amount.text.strip()
            qtxt = s.ids.quantity_input.text.strip()
            unit = float(atxt) if atxt else 0.0
            qty = int(float(qtxt)) if qtxt else 1
            if qty < 1: qty = 1
            total = unit * qty
            if qty == 1:
                s.ids.total_label.text = "Total: $" + format(total, ",.2f")
            else:
                s.ids.total_label.text = "Total: $" + format(total, ",.2f") + "  (" + str(qty) + " x $" + format(unit, ",.2f") + ")"
        except Exception:
            pass
    def go_back(self):
        self.editing_live_id = None
        self.editing_note_id = None
        self.load_live()
        self.load_notes()
        self.root.current = "dashboard"
    def open_add_live(self):
        self.editing_live_id = None
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = ""
        s.ids.amount.text = ""
        s.ids.category.text = "Food"
        self.live_date = today_str()
        s.ids.date_btn.text = "Date: " + self.live_date + " - tap to change"
        s.ids.refund_check.active = False
        s.ids.note.text = ""
        try:
            s.ids.location_input.text = ""
            s.ids.quantity_input.text = "1"
            s.ids.total_label.text = "Total: $0.00"
        except Exception:
            pass
        self.root.current = "addlive"
    def save_live(self):
        s = self.root.get_screen("addlive")
        item = s.ids.item_name.text.strip()
        amount_text = s.ids.amount.text.strip()
        category = s.ids.category.text.strip() or "Other"
        note = s.ids.note.text.strip()
        refund = 1 if s.ids.refund_check.active else 0
        try:
            location = s.ids.location_input.text.strip()
        except Exception:
            location = ""
        try:
            qtxt = s.ids.quantity_input.text.strip()
            quantity = int(float(qtxt)) if qtxt else 1
            if quantity < 1: quantity = 1
        except Exception:
            quantity = 1
        # Amount box = price per piece. Total = price x pieces.
        unit_price = float(amount_text) if amount_text else 0.0
        total_amount = unit_price * quantity
        if not item:
            self.show_message("Need item", "What did you buy? Type item name.")
            return
        amount = total_amount
        if self.editing_live_id:
            self.cursor.execute("UPDATE transactions SET amount=?, category=?, note=?, date=?, item_name=?, refund_check=?, location=?, quantity=?, unit_price=? WHERE id=?", (amount, category, note, self.live_date, item, refund, location, quantity, unit_price, self.editing_live_id))
        else:
            self.cursor.execute("INSERT INTO transactions (amount, category, note, date, item_name, refund_check, location, quantity, unit_price) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (amount, category, note, self.live_date, item, refund, location, quantity, unit_price))
        self.conn.commit()
        self.editing_live_id = None
        self.show_message("Saved", "Live entry saved. You can check it later for refund.")
        self.load_live()
    def edit_live(self, row_id):
        self.cursor.execute("SELECT amount, category, note, date, item_name, refund_check, location, quantity, unit_price FROM transactions WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        amount, category, note, dstr, item, refund = r[0], r[1], r[2], r[3], r[4], r[5]
        loc_val = r[6] if len(r) > 6 else ""
        qty_val = r[7] if len(r) > 7 else 1
        unit_val = r[8] if len(r) > 8 and r[8] else amount
        self.editing_live_id = row_id
        self.live_date = dstr or today_str()
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = item or ""
        s.ids.amount.text = str(amount) if amount else ""
        s.ids.category.text = category or "Other"
        s.ids.date_btn.text = "Date: " + self.live_date + " - tap to change"
        s.ids.refund_check.active = bool(refund)
        s.ids.note.text = note or ""
        try:
            s.ids.location_input.text = loc_val or ""
            s.ids.quantity_input.text = str(qty_val) if qty_val else "1"
            # Show unit price in Amount box, total is calculated on save
            s.ids.amount.text = str(unit_val) if unit_val else str(amount)
        except Exception:
            pass
        self.update_total_label()
        self.root.current = "addlive"
    def delete_live(self, row_id):
        self.cursor.execute("DELETE FROM transactions WHERE id=?", (row_id,))
        self.conn.commit()
        self.load_live()
    def show_refund_list(self):
        self.cursor.execute("SELECT item_name, amount, category, date, note FROM transactions WHERE refund_check=1 ORDER BY date DESC")
        rows = self.cursor.fetchall()
        if not rows:
            self.show_message("Refund List - empty", "No entries ticked for refund check.")
            return
        parts = []
        for r in rows:
            parts.append("- " + str(r[0]) + " - $" + format(r[1], ".2f") + " | " + str(r[2]) + " | " + str(r[3]))
        txt = chr(10).join(parts)
        self.show_message("Refund / Settlement Check List", txt[:800])
    def toggle_date_group(self, dstr):
        if dstr in self.collapsed_dates:
            self.collapsed_dates.remove(dstr)
        else:
            self.collapsed_dates.add(dstr)
        self.load_live()
    def load_live(self):
        box = self.root.get_screen("dashboard").ids.transaction_list
        box.clear_widgets()
        self.cursor.execute("SELECT id, amount, category, note, date, item_name, refund_check, location, quantity, unit_price FROM transactions ORDER BY date DESC, id DESC")
        rows = self.cursor.fetchall()
        total = sum(r[1] for r in rows)
        self.root.get_screen("dashboard").ids.monthly_expense.text = "Total Spent (Live): $" + format(total, ",.2f") + "  |  " + str(len(rows)) + " entries"
        try:
            budget = self.get_budget(); ym = date.today().strftime("%Y-%m")
            mtotal = sum(r[1] for r in rows if str(r[4])[:7] == ym)
            if budget:
                pct = int(mtotal/budget*100); left = budget-mtotal
                score = 100 if pct<=70 else 86 if pct<=85 else 72 if pct<=100 else 55
                bar = "#" * min(20,int(pct/5)) + "-" * max(0,20-min(20,int(pct/5)))
                self.root.get_screen("dashboard").ids.budget_home.text = date.today().strftime("%B") + " Budget\n[b][size=28]$" + format(budget,",.0f") + "[/size][/b]    Health Score " + str(score) + "\n/ $" + format(mtotal,",.0f") + " spent   " + str(pct) + "%\n" + bar + "\n$" + format(left,",.0f") + " left"
            else:
                self.root.get_screen("dashboard").ids.budget_home.text = date.today().strftime("%B") + " Budget\n[b][size=28]$" + format(mtotal,",.2f") + "[/size][/b] spent\nTap here to set monthly budget in Analytics"
        except Exception:
            pass
        if not rows:
            box.add_widget(Label(text="No live entries yet. Tap + Live Entry.", font_size=16, size_hint_y=None, height=44))
            return
        # Group by date first, so collapse hides ALL entries of that day
        grouped = {}
        order = []
        for r in rows:
            dstr = r[4]
            if dstr not in grouped:
                grouped[dstr] = []
                order.append(dstr)
            grouped[dstr].append(r)
        for dstr in order:
            day_rows = grouped[dstr]
            day_total = sum(x[1] for x in day_rows)
            is_collapsed = dstr in self.collapsed_dates
            arrow = "[+] " if is_collapsed else "[-] "
            state = "tap to show" if is_collapsed else "tap to hide"
            header = Button(text=arrow + pretty_date(dstr) + " - $" + format(day_total, ",.2f") + " - " + state, font_size=17, bold=True, size_hint_y=None, height=44, halign="left", valign="middle")
            header.text_size = (self.root.width-30, None)
            header.bind(on_release=lambda x, dd=dstr: self.toggle_date_group(dd))
            box.add_widget(header)
            if is_collapsed:
                continue
            for row_id, amount, category, note, dstr2, item, refund, loc_v, qty_v, unit_v in day_rows:
                refund_txt = "  [KEEP FOR REFUND]" if refund else ""
                qty_txt = " x" + str(qty_v) if qty_v and int(qty_v) != 1 else ""
                loc_txt = " @ " + str(loc_v) if loc_v else ""
                # amount stored = TOTAL (unit x qty). Show total + breakdown if qty > 1
                if qty_v and int(qty_v) > 1 and unit_v:
                    breakdown = " (" + str(qty_v) + " x $" + format(unit_v, ",.2f") + ")"
                else:
                    breakdown = ""
                row_box = BoxLayout(orientation="vertical", size_hint_y=None, height=78, spacing=2)
                main_txt = str(item or "Untitled") + qty_txt + "  -  $" + format(amount, ",.2f") + breakdown + "  |  " + str(category or "Other") + loc_txt + refund_txt
                lbl = Label(text=main_txt, font_size=16, halign="left", valign="middle", size_hint_y=None, height=28)
                lbl.text_size = (self.root.width-30, None)
                row_box.add_widget(lbl)
                if note:
                    nlbl = Label(text=note, font_size=14, halign="left", valign="middle", size_hint_y=None, height=20)
                    nlbl.text_size = (self.root.width-30, None)
                    row_box.add_widget(nlbl)
                btn_row = BoxLayout(size_hint_y=None, height=28, spacing=8)
                e = Button(text="Edit", font_size=14); d = Button(text="Delete", font_size=14)
                e.bind(on_release=lambda x, rid=row_id: self.edit_live(rid))
                d.bind(on_release=lambda x, rid=row_id: self.delete_live(rid))
                btn_row.add_widget(e); btn_row.add_widget(d)
                row_box.add_widget(btn_row)
                box.add_widget(row_box)
    def open_add_note(self):
        self.editing_note_id = None
        s = self.root.get_screen("addnote")
        s.ids.note_item.text = ""; s.ids.note_amount.text = ""; s.ids.note_category.text = "Food"
        self.note_date = today_str()
        s.ids.note_date_btn.text = "Date: " + self.note_date + " - tap to change"
        s.ids.note_text.text = ""
        self.root.current = "addnote"
    def save_note(self):
        s = self.root.get_screen("addnote")
        item = s.ids.note_item.text.strip()
        amt_txt = s.ids.note_amount.text.strip()
        category = s.ids.note_category.text.strip() or "Other"
        note = s.ids.note_text.text.strip()
        if not item and not note:
            self.show_message("Need something", "Type what to buy, or a reminder.")
            return
        if not item: item = note[:30]
        try: amt = float(amt_txt) if amt_txt else 0.0
        except Exception: amt = 0.0
        if self.editing_note_id:
            self.cursor.execute("UPDATE quick_notes SET item_name=?, expected_amount=?, category=?, date=?, note=? WHERE id=?", (item, amt, category, self.note_date, note, self.editing_note_id))
        else:
            self.cursor.execute("INSERT INTO quick_notes (item_name, expected_amount, category, date, note) VALUES (?, ?, ?, ?, ?)", (item, amt, category, self.note_date, note))
        self.conn.commit()
        self.editing_note_id = None
        self.show_message("Note saved", "Quick Note saved. It is NOT counted in spending.")
        self.load_notes()
    def edit_note(self, row_id):
        self.cursor.execute("SELECT item_name, expected_amount, category, date, note FROM quick_notes WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        item, amt, cat, dstr, note = r
        self.editing_note_id = row_id
        self.note_date = dstr or today_str()
        s = self.root.get_screen("addnote")
        s.ids.note_item.text = item or ""
        s.ids.note_amount.text = "" if not amt else str(amt)
        s.ids.note_category.text = cat or "Other"
        s.ids.note_date_btn.text = "Date: " + self.note_date + " - tap to change"
        s.ids.note_text.text = note or ""
        self.root.current = "addnote"
    def delete_note(self, row_id):
        self.cursor.execute("DELETE FROM quick_notes WHERE id=?", (row_id,))
        self.conn.commit()
        self.load_notes()
    def complete_note_to_live(self, row_id):
        self.cursor.execute("SELECT item_name, expected_amount, category, date, note FROM quick_notes WHERE id=?", (row_id,))
        r = self.cursor.fetchone()
        if not r: return
        item, amt, cat, dstr, note = r
        self.cursor.execute("DELETE FROM quick_notes WHERE id=?", (row_id,))
        self.conn.commit()
        self.editing_live_id = None
        self.live_date = dstr or today_str()
        s = self.root.get_screen("addlive")
        s.ids.item_name.text = item or ""
        s.ids.amount.text = "" if not amt else str(amt)
        s.ids.category.text = cat or "Other"
        s.ids.date_btn.text = "Date: " + self.live_date + " - tap to change"
        s.ids.refund_check.active = False
        s.ids.note.text = note or ""
        self.load_notes()
        self.show_message("Bought it?", "Note moved to Live. Check amount and tap Save Live Entry.")
        self.root.current = "addlive"
    def load_notes(self):
        box = self.root.get_screen("quicknotes").ids.notes_list
        box.clear_widgets()
        self.cursor.execute("SELECT id, item_name, expected_amount, category, date, note, done FROM quick_notes ORDER BY date ASC, id DESC")
        rows = self.cursor.fetchall()
        self.root.get_screen("quicknotes").ids.notes_count.text = str(len(rows)) + " notes - tap Bought it when you buy it"
        if not rows:
            box.add_widget(Label(text="No quick notes. Tap + New Quick Note before going to market.", font_size=16, size_hint_y=None, height=44))
            return
        cur = None
        for row_id, item, amt, cat, dstr, note, done in rows:
            if dstr != cur:
                cur = dstr
                h = Label(text=pretty_date(dstr), font_size=18, bold=True, halign="left", valign="middle", size_hint_y=None, height=32)
                h.text_size = (self.root.width-30, None)
                box.add_widget(h)
            amt_txt = "  ~ $" + format(amt, ",.0f") if amt else ""
            row_box = BoxLayout(orientation="vertical", size_hint_y=None, height=82, spacing=2)
            main_txt = str(item or "Note") + "  |  " + str(cat or "Other") + amt_txt
            lbl = Label(text=main_txt, font_size=16, halign="left", valign="middle", size_hint_y=None, height=28)
            lbl.text_size = (self.root.width-30, None)
            row_box.add_widget(lbl)
            if note:
                nlbl = Label(text=note, font_size=14, halign="left", valign="middle", size_hint_y=None, height=20)
                nlbl.text_size = (self.root.width-30, None)
                row_box.add_widget(nlbl)
            btn_row = BoxLayout(size_hint_y=None, height=30, spacing=6)
            bought = Button(text="Bought it -> Live", font_size=13)
            e = Button(text="Edit", font_size=13); d = Button(text="Delete", font_size=13)
            bought.bind(on_release=lambda x, rid=row_id: self.complete_note_to_live(rid))
            e.bind(on_release=lambda x, rid=row_id: self.edit_note(rid))
            d.bind(on_release=lambda x, rid=row_id: self.delete_note(rid))
            btn_row.add_widget(bought); btn_row.add_widget(e); btn_row.add_widget(d)
            row_box.add_widget(btn_row)
            box.add_widget(row_box)
    def open_file_manager(self):
        # Android: use system file picker (SAF). No storage permission needed.
        # User taps CSV in Documents/Downloads, Android gives app that one file.
        try:
            from android import activity as android_activity
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            intent.addCategory(Intent.CATEGORY_OPENABLE)
            intent.setType("*/*")
            intent.putExtra(Intent.EXTRA_MIME_TYPES, ["text/csv", "text/comma-separated-values", "application/csv", "text/plain"])
            def on_result(request_code, result_code, data):
                try:
                    android_activity.unbind(on_activity_result=on_result)
                except Exception:
                    pass
                if result_code != -1 or data is None:  # RESULT_OK = -1
                    return
                uri = data.getData()
                if uri is None:
                    return
                try:
                    resolver = PythonActivity.mActivity.getContentResolver()
                    stream = resolver.openInputStream(uri)
                    InputStreamReader = autoclass("java.io.InputStreamReader")
                    BufferedReader = autoclass("java.io.BufferedReader")
                    reader = BufferedReader(InputStreamReader(stream, "UTF-8"))
                    parts = []
                    while True:
                        line = reader.readLine()
                        if line is None:
                            break
                        parts.append(str(line))
                    reader.close()
                    text = "\n".join(parts)
                    from kivy.clock import Clock
                    Clock.schedule_once(lambda dt, tx=text: self.import_csv(text=tx), 0)
                except Exception as e:
                    from kivy.clock import Clock
                    Clock.schedule_once(lambda dt: self.show_message("Import error", str(e)), 0)
            android_activity.bind(on_activity_result=on_result)
            PythonActivity.mActivity.startActivityForResult(intent, 9911)
            return
        except Exception:
            pass
        # Desktop / Pydroid fallback: old folder chooser
        start = "/storage/emulated/0/Documents"
        if not os.path.exists(start):
            start = str(Path.home())
        content = BoxLayout(orientation="vertical", spacing=8, padding=8)
        chooser = FileChooserListView(path=start, filters=["*.csv", "*.CSV"])
        content.add_widget(chooser)
        btn_row = BoxLayout(size_hint_y=None, height=54, spacing=8)
        ok = Button(text="Import Selected CSV", font_size=16); cancel = Button(text="Cancel", font_size=16)
        btn_row.add_widget(ok); btn_row.add_widget(cancel)
        content.add_widget(btn_row)
        popup = Popup(title="Import CSV - Live entries", content=content, size_hint=(0.95, 0.92))
        def do_import(x):
            p = chooser.selection[0] if chooser.selection else ""
            popup.dismiss()
            if p: self.import_csv(p)
        ok.bind(on_release=do_import); cancel.bind(on_release=popup.dismiss)
        popup.open()
    def import_csv(self, path=None, text=None):
        try:
            if text is not None:
                if text[:2] == "PK":
                    self.show_message("That is Excel, not CSV", "Save As / Download as CSV first, then import that CSV.")
                    return
                lines = text.splitlines(True)
            else:
                with open(path, "rb") as bf:
                    magic = bf.read(2)
                if magic == b"PK":
                    self.show_message("That is Excel, not CSV", "Save As / Download as CSV first, then import that CSV.")
                    return
                with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
                    lines = f.readlines()
            if not lines or not "".join(lines).strip():
                self.show_message("File read empty", "Android gave app an empty file. Try picking CSV from Downloads folder.")
                return
            header_idx = None
            for i, line in enumerate(lines):
                lower = line.lower()
                if "date" in lower and ("item" in lower or "description" in lower or "amount" in lower):
                    header_idx = i
                    break
            if header_idx is None:
                header_idx = 0
            import io
            reader = csv.DictReader(io.StringIO("".join(lines[header_idx:])))
            if not reader.fieldnames:
                self.show_message("Import", "No columns found.")
                return
            cols = {str(c).lower().strip(): c for c in reader.fieldnames if c}
            def get(row, *names):
                # exact column match first, then contains - avoids "total" matching wrong column
                for name in names:
                    if name in cols:
                        val = row.get(cols[name])
                        if val is not None and str(val).strip() != "":
                            return str(val).strip()
                for name in names:
                    for key in cols:
                        if name in key:
                            val = row.get(cols[key])
                            if val is not None and str(val).strip() != "":
                                return str(val).strip()
                return ""
            def money(s):
                try:
                    return float(str(s).replace(",", "").replace("$", "").replace("\u20b9", "").replace("Rs", "").strip() or 0)
                except Exception:
                    return 0.0
            imported = 0
            skipped = 0
            for row in reader:
                try:
                    item = get(row, "item_name", "item", "description", "name", "product", "title")
                    if not item or item.lower() in ("total", "total spent", "grand total"):
                        skipped += 1
                        continue
                    qty_raw = get(row, "quantity", "qty", "pieces", "count")
                    try:
                        quantity = int(float(qty_raw)) if qty_raw else 1
                    except Exception:
                        quantity = 1
                    if quantity < 1:
                        quantity = 1
                    unit_price = money(get(row, "unit_price", "unit price", "price per piece"))
                    amount = money(get(row, "total amount", "amount", "total", "value"))
                    # Grok bug fixed: if amount came from a unit-price-only sheet, amount==unit and qty>1
                    if amount == 0 and unit_price > 0:
                        amount = unit_price * quantity
                    if unit_price == 0 and amount > 0:
                        unit_price = amount / quantity
                    if amount == 0:
                        skipped += 1
                        continue
                    category = get(row, "category", "cat", "type") or "Other"
                    note = get(row, "note", "notes", "remarks")
                    location = get(row, "location", "store", "place", "shop")
                    refund_raw = get(row, "refund_check", "refund", "keep_for_refund").lower()
                    refund = 1 if refund_raw in ("1", "true", "yes", "y") else 0
                    date_raw = get(row, "date", "transaction_date")
                    dstr = today_str()
                    if date_raw:
                        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d", "%d-%b-%Y", "%b %d, %Y"):
                            try:
                                dstr = datetime.strptime(date_raw[:12].strip(), fmt).strftime("%Y-%m-%d")
                                break
                            except Exception:
                                continue
                    self.cursor.execute(
                        "INSERT INTO transactions (amount, category, note, date, item_name, refund_check, location, quantity, unit_price) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (amount, category, note, dstr, item, refund, location, quantity, unit_price),
                    )
                    imported += 1
                except Exception:
                    skipped += 1
                    continue
            self.conn.commit()
            self.load_live()
            self.show_message("Import Successful", f"{imported} imported, {skipped} skipped (total/empty rows).")
        except Exception as e:
            self.show_message("Import Error", str(e)[:250])

    def export_csv(self):
        try:
            import csv as _csv, io
            self.cursor.execute("SELECT amount, category, note, date, item_name, refund_check, location, quantity, unit_price FROM transactions ORDER BY date DESC, id DESC")
            rows = self.cursor.fetchall()
            if not rows:
                self.show_message("Nothing to export", "No live entries yet. Import or add one first.")
                return
            buf = io.StringIO(); w = _csv.writer(buf)
            w.writerow(["date","item","category","quantity","unit_price","total amount","location","notes","refund_check"])
            for amt,cat,note,dstr,item,ref,loc,qty,unit in rows:
                w.writerow([dstr,item,cat,qty,unit,amt,loc,note,ref])
            text = buf.getvalue()
            # Android: let user pick where to save (SAF), no storage permission needed
            try:
                from android import activity as android_activity
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent(Intent.ACTION_CREATE_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType("text/csv")
                intent.putExtra(Intent.EXTRA_TITLE, "pocket_analytics_export.csv")
                def on_result(request_code, result_code, data):
                    try: android_activity.unbind(on_activity_result=on_result)
                    except Exception: pass
                    if result_code != -1 or data is None: return
                    try:
                        uri = data.getData()
                        resolver = PythonActivity.mActivity.getContentResolver()
                        stream = resolver.openOutputStream(uri)
                        String = autoclass("java.lang.String")
                        stream.write(String(text).getBytes("UTF-8")); stream.close()
                        from kivy.clock import Clock
                        Clock.schedule_once(lambda dt: self.show_message("Exported", f"{len(rows)} entries saved where you picked."), 0)
                    except Exception as e:
                        from kivy.clock import Clock
                        Clock.schedule_once(lambda dt: self.show_message("Export failed", str(e)[:200]), 0)
                android_activity.bind(on_activity_result=on_result)
                PythonActivity.mActivity.startActivityForResult(intent, 9912)
                return
            except Exception:
                pass
            out = "pocket_analytics_export.csv"
            with open(out, "w", newline="", encoding="utf-8") as f: f.write(text)
            self.show_message("Exported", f"{len(rows)} entries saved: {out}")
        except Exception as e:
            self.show_message("Export failed", str(e)[:200])
    def get_budget(self):
        try:
            self.cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
            self.cursor.execute("SELECT value FROM settings WHERE key='monthly_budget'")
            r=self.cursor.fetchone(); return float(r[0]) if r else 0.0
        except Exception: return 0.0
    def save_budget(self):
        a=self.root.get_screen("analytics")
        try: val=float(a.ids.budget_input.text or 0)
        except Exception: val=0
        self.cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        self.cursor.execute("INSERT OR REPLACE INTO settings (key,value) VALUES ('monthly_budget',?)",(str(val),))
        self.conn.commit(); self.load_analytics()
    def load_analytics(self):
        a=self.root.get_screen("analytics")
        budget=self.get_budget()
        if budget and not a.ids.budget_input.text: a.ids.budget_input.text=str(int(budget)) if budget==int(budget) else str(budget)
        now=date.today(); ym=now.strftime("%Y-%m"); days_in_month=calendar.monthrange(now.year,now.month)[1]; day=now.day
        self.cursor.execute("SELECT amount,category,date,refund_check FROM transactions WHERE substr(date,1,7)=?",(ym,))
        rows=self.cursor.fetchall()
        total=sum(float(r[0] or 0) for r in rows); count=len(rows)
        mean_entry=total/count if count else 0
        mean_day=total/day if day else 0
        projected=mean_day*days_in_month
        # Budget + limiter: compare pace, not just total. Expected by today = budget * day/days
        if budget>0:
            left=budget-total; pct=total/budget*100; expected=budget*day/days_in_month
            a.ids.budget_label.text=f"This month: ${total:,.2f} of ${budget:,.2f}  ({pct:.0f}%)\nLeft: ${left:,.2f}   |   Should be near: ${expected:,.2f} by today"
            if total>budget: status,score=f"🔴 LIMIT EXCEEDED by ${total-budget:,.2f}",55
            elif projected>budget: status,score=f"🟠 OVER PACE: at this mean you will hit ${projected:,.2f}",72
            elif total>expected*1.10: status,score="🟡 Slightly above mean pace",85
            else: status,score="🟢 IN LINE with budget / mean pace",100
            a.ids.limiter_label.text=status
        else:
            a.ids.budget_label.text=f"This month: ${total:,.2f}\nSet a monthly budget above, then Save Budget."
            a.ids.limiter_label.text="⚪ No limiter yet - set budget first"; score=100
        a.ids.mean_label.text=f"Mean expense: ${mean_entry:,.2f} per entry ({count} entries)\nMean per day: ${mean_day:,.2f}  |  Projected month: ${projected:,.2f}\nSafe mean per day: ${budget/days_in_month:,.2f}" if budget else f"Mean expense: ${mean_entry:,.2f} per entry ({count} entries)\nMean per day: ${mean_day:,.2f}  |  Projected month: ${projected:,.2f}"
        a.ids.score_label.text=f"Health Score: {score}/100"
        # Pie by category, this month
        from collections import defaultdict
        by=defaultdict(float)
        for amt,cat,dstr,ref in rows: by[str(cat or "Other")]+=float(amt or 0)
        colors=[(0.20,0.55,0.95),(0.95,0.45,0.20),(0.25,0.80,0.45),(0.90,0.75,0.20),(0.70,0.35,0.90),(0.20,0.80,0.85),(0.95,0.35,0.55),(0.60,0.60,0.60),(0.45,0.30,0.20)]
        data=[(k,v,colors[i%len(colors)]) for i,(k,v) in enumerate(sorted(by.items(),key=lambda x:-x[1])) if v>0]
        a.ids.pie_box.clear_widgets(); pie=PieChart(size_hint=(1,1)); pie.set_data(data); a.ids.pie_box.add_widget(pie)
        a.ids.pie_legend.text="\n".join([f"■ {k}: ${v:,.2f} ({v/total*100:.1f}%)" if total else f"■ {k}: ${v:,.2f}" for k,v,c in data]) or "No spending this month yet."
        refund=sum(1 for r in rows if r[3])
        a.ids.insights_label.text=f"- Biggest: {max(by,key=by.get) if by else '-'}\n- Entries kept for refund check: {refund}\n- Quick Notes are not counted"

if __name__ == "__main__":
    TransactionTracker().run()
