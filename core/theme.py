from tkinter import ttk

# ---------- палитра (тёмная тема) ----------
BG = '#16191f'
PANEL = '#1f242c'
FIELD = '#2a303a'
HOVER = '#363e4a'
TEXT = '#e6e9ef'
MUTED = '#8a93a3'
ACCENT = '#3ba776'
DANGER = '#e5484d'
WARNING = '#f0a030'
OFF = '#5b6472'

FONT = 'Segoe UI'


def apply_theme(root):
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use('clam')

    style.configure('.', background=BG, foreground=TEXT, font=(FONT, 10),
                    bordercolor=PANEL, focuscolor=PANEL, troughcolor=PANEL)

    style.configure('TFrame', background=BG)
    style.configure('Card.TFrame', background=PANEL)
    style.configure('TLabel', background=BG, foreground=TEXT)
    style.configure('Card.TLabel', background=PANEL, foreground=TEXT)
    style.configure('Muted.TLabel', background=PANEL, foreground=MUTED, font=(FONT, 9))
    style.configure('Section.TLabel', background=PANEL, foreground=MUTED, font=(FONT, 9, 'bold'))
    style.configure('Title.TLabel', background=BG, foreground=TEXT, font=(FONT, 16, 'bold'))
    style.configure('Status.TLabel', background=PANEL, foreground=MUTED, font=(FONT, 9), padding=(10, 4))

    style.configure('TButton', background=FIELD, foreground=TEXT, borderwidth=0, padding=(10, 6))
    style.map('TButton', background=[('active', HOVER), ('pressed', HOVER)])
    style.configure('Accent.TButton', background=ACCENT, foreground='white', font=(FONT, 10, 'bold'), padding=(10, 8))
    style.map('Accent.TButton', background=[('active', '#46bd88')])
    style.configure('Off.TButton', background=OFF, foreground='white', font=(FONT, 10, 'bold'), padding=(10, 8))
    style.map('Off.TButton', background=[('active', '#6b7584')])
    style.configure('Danger.TButton', background=FIELD, foreground='#ff8a8d')
    style.map('Danger.TButton', background=[('active', '#4a2a2e')])

    style.configure('Card.TCheckbutton', background=PANEL, foreground=TEXT,
                    indicatorbackground=FIELD, indicatorforeground=TEXT)
    style.map('Card.TCheckbutton', background=[('active', PANEL)],
              indicatorbackground=[('selected', ACCENT)])

    style.configure('TCombobox', fieldbackground=FIELD, background=FIELD, foreground=TEXT,
                    arrowcolor=TEXT, borderwidth=0, padding=4)
    style.map('TCombobox', fieldbackground=[('readonly', FIELD)], foreground=[('readonly', TEXT)],
              selectbackground=[('readonly', FIELD)], selectforeground=[('readonly', TEXT)])
    root.option_add('*TCombobox*Listbox.background', FIELD)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', ACCENT)
    root.option_add('*TCombobox*Listbox.font', (FONT, 10))

    style.configure('Treeview', background=FIELD, fieldbackground=FIELD, foreground=TEXT,
                    rowheight=24, borderwidth=0)
    style.map('Treeview', background=[('selected', HOVER)])
    style.configure('Treeview.Heading', background=PANEL, foreground=MUTED, font=(FONT, 9, 'bold'),
                    borderwidth=0, relief='flat')
    style.map('Treeview.Heading', background=[('active', PANEL)])

    style.configure('Vertical.TScrollbar', background=FIELD, troughcolor=PANEL, arrowcolor=MUTED, borderwidth=0)
    style.map('Vertical.TScrollbar', background=[('active', HOVER)])
