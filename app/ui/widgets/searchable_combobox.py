import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui import fonts


class SearchableCombobox:
    """An Entry + '▼' button that opens a filterable popup Listbox below it,
    mimicking an autocomplete combobox. Extracted from the duplicated
    contractor-picker pattern in mapping_screen.py / template_add.py."""

    def __init__(self, parent, options, on_select=None, width=60):
        self.options = list(options)
        self.on_select = on_select

        self.frame = ttk.Frame(parent, width=width)

        self.entry = ttk.Entry(self.frame, bootstyle=INFO, font=fonts.LISTBOX)
        self.entry.pack(side=LEFT, fill=X, expand=YES)

        self.dropdown_btn = ttk.Button(self.frame, text="▼", bootstyle=(INFO, LINK), command=self.toggle_all_options)
        self.dropdown_btn.pack(side=LEFT)

        self.popup = ttk.Toplevel(parent)
        self.popup.withdraw()
        self.popup.wm_overrideredirect(True)

        scrollbar = ttk.Scrollbar(self.popup, orient=VERTICAL)
        self.popup_listbox = tk.Listbox(self.popup, height=6, exportselection=False, font=fonts.LISTBOX, yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.popup_listbox.yview)

        scrollbar.pack(side=RIGHT, fill=Y)
        self.popup_listbox.pack(side=LEFT, fill=BOTH, expand=YES)

        self.entry.bind("<KeyRelease>", self.on_keypress)
        self.entry.bind("<Down>", self.focus_popup_list)
        self.popup_listbox.bind("<ButtonRelease-1>", self.on_popup_select)
        self.popup_listbox.bind("<Return>", self.on_popup_select)

        self.entry.winfo_toplevel().bind("<Button-1>", self.close_popup, add="+")

    def grid(self, **kwargs):
        self.frame.grid(**kwargs)

    def pack(self, **kwargs):
        self.frame.pack(**kwargs)

    def set(self, text):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, text)

    def get(self):
        return self.entry.get()

    def show_popup_below_entry(self, items_to_show):
        self.popup_listbox.delete(0, tk.END)
        for name in items_to_show:
            self.popup_listbox.insert(tk.END, name)

        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height()
        w = self.entry.winfo_width()

        self.popup.geometry(f"{w}x130+{x}+{y}")
        self.popup.deiconify()
        self.popup.lift()

    def toggle_all_options(self):
        if self.popup.winfo_viewable():
            self.popup.withdraw()
        else:
            self.entry.focus_set()
            self.show_popup_below_entry(self.options)

    def on_keypress(self, event):
        if event.keycode == 229 or event.keysym in ("Return", "space", "Up", "Down", "Escape"):
            return

        typed_text = self.entry.get().strip().lower()

        if not typed_text:
            self.popup.withdraw()
            return

        filtered = [name for name in self.options if typed_text in name.lower()]

        if filtered:
            self.show_popup_below_entry(filtered)
        else:
            self.popup.withdraw()

    def focus_popup_list(self, event):
        if self.popup.winfo_viewable():
            self.popup_listbox.focus_set()
            self.popup_listbox.selection_set(0)

    def on_popup_select(self, event):
        if not self.popup_listbox.curselection():
            return
        selected_name = self.popup_listbox.get(self.popup_listbox.curselection()[0])

        self.set(selected_name)
        self.popup.withdraw()

        if self.on_select:
            self.on_select(selected_name)

    def close_popup(self, event):
        if not self.popup.winfo_exists():
            return

        try:
            if "button" in str(event.widget).lower() and event.widget.cget("text") == "▼":
                return
        except Exception:
            pass

        if event.widget != self.entry and event.widget != self.popup_listbox:
            self.popup.withdraw()
