import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui import fonts
from ttkbootstrap.dialogs import Messagebox
from PIL import Image, ImageTk
from pathlib import Path
from services.export_service import ExportService
from services.kouji_service import KoujiService
from services.sekousha_service import SekoushaService
import threading
from core.path_utils import get_resource_path

CATEGORIES = {
    "5日":  5,
    "10日": 10,
    "15日": 15,
    "20日": 20,
    "25日": 25,
    "末日": 99,
}

class DashboardScreen(ttk.Frame):
    def __init__(self, master, export_service: 'ExportService', kouji_service: 'KoujiService', sekousha_service: 'SekoushaService', on_manage_mappings):
        super().__init__(master, padding=10)
        self.export_service = export_service
        self.kouji_service = kouji_service
        self.sekousha_service = sekousha_service
        self.on_manage_mappings = on_manage_mappings # Callback to switch screen
        self.category_vars = {label: ttk.BooleanVar() for label in CATEGORIES}
        
        try:
            self.sekoushas: list = self.sekousha_service.get_all_sekoushas()
        except Exception as e:
            Messagebox.show_error(f"施工者リストの取得に失敗しました:\n{e}", "エラー")
            self.sekoushas = []

        # API Params
        self.seikyuu_ym_var = ttk.StringVar()
        # self.sougou_var = ttk.BooleanVar()
        self.soukatsu_var = ttk.BooleanVar()
        self.kouji_var = ttk.StringVar()
        self.kouji_code_valid = ttk.BooleanVar(value=False)
        self.current_sekousha_id = None
        
        self.selected_sekousha = None
        self.sekousha_names = [s['name'] for s in self.sekoushas]
        
        self.setup_ui()

    def setup_ui(self):
        # ── Header ──────────────────────────────────────────────────────
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", padx=15)

        try:
            logo_path = get_resource_path("app/assets/images/logo.png")

            image = Image.open(logo_path).resize((150, 90))
            self.logo_image = ImageTk.PhotoImage(image)
            image_label = ttk.Label(header_frame, image=self.logo_image)
            image_label.pack(side=LEFT)
        except Exception:
            ttk.Label(header_frame, text="LOGO", font=fonts.HEADER).pack(side=LEFT)

        header_label = ttk.Label(header_frame, text="TKKS 請求書エクセル出力", font=fonts.TITLE)
        header_label.pack(side=LEFT, padx=12)

        # Settings Button (Link-style)
        settings_btn = ttk.Button(header_frame, text="マッピング設定", bootstyle=INFO, command=self.on_manage_mappings)
        settings_btn.pack(side=RIGHT)

        ttk.Separator(self, bootstyle=INFO).pack(fill="x", padx=16, pady=8)

        param_frame = ttk.Frame(self)
        param_frame.pack(fill="x", padx=12, pady=20)
        
        param_frame.columnconfigure(0, minsize=130)
        param_frame.columnconfigure(1, minsize=500)

        # 請求年月
        ttk.Label(param_frame, text="請求年月：", font=fonts.FORM_LABEL).grid(row=0, column=0, sticky="w", padx=(0, 10))

        seikyuu_toggle_frame = ttk.Frame(param_frame)
        seikyuu_toggle_frame.grid(row=0, column=1, sticky="w")

        self.seikyuu_ym_entry = ttk.Entry(seikyuu_toggle_frame, bootstyle=INFO, textvariable=self.seikyuu_ym_var, width=15)
        self.seikyuu_ym_entry.pack(side=LEFT)

        # 総合
        # ttk.Checkbutton(param_frame, text="総合", variable=self.sougou_var, bootstyle="info-round-toggle").grid(row=0, column=2, padx=(20, 0), sticky="w")

        # 総括
        ttk.Checkbutton(
            seikyuu_toggle_frame,
            text="総括書",
            variable=self.soukatsu_var,
            bootstyle="info-round-toggle",
            command=self.toggle_soukatsu
        ).pack(side=LEFT, padx=(12, 0))

        # 工事
        self.kouji_soukatsu_label = ttk.Label(param_frame, text="工事コード：", font=fonts.FORM_LABEL)
        self.kouji_soukatsu_label.grid(row=1, column=0, sticky="w", padx=(0, 10), pady=(10,0))

        self.kouji_input_frame = ttk.Frame(param_frame)
        self.kouji_input_frame.grid(row=1, column=1, sticky="w", pady=(10,0), columnspan=2)

        self.kouji_code_entry = ttk.Entry(self.kouji_input_frame, bootstyle=INFO, textvariable=self.kouji_var, width=15)
        self.kouji_code_entry.pack(side=LEFT)

        self.kouji_code_entry.bind("<FocusOut>", self.handle_focus_out)

        self.kouji_name_label = ttk.Label(self.kouji_input_frame, text="", font=fonts.FORM_LABEL)
        self.kouji_name_label.pack(side=LEFT, padx=(20, 0))
        
        # Sekousha Combobox (Initially hidden)
        self.entry_group = ttk.Frame(param_frame, width=60)
        
        self.sekousha_entry = ttk.Entry(self.entry_group, bootstyle=INFO, font=fonts.LISTBOX)
        self.sekousha_entry.pack(side=LEFT, fill=X, expand=YES)
        
        dropdown_btn = ttk.Button(self.entry_group, text="▼", bootstyle=(INFO, LINK), command=self.toggle_all_options)
        dropdown_btn.pack(side=LEFT)
        
        # --- Hidden Floating Listbox Layer ---
        self.popup = ttk.Toplevel(self)
        self.popup.withdraw()
        self.popup.wm_overrideredirect(True)
        
        # Add a scrollbar to the popup list in case the contractor list gets long
        scrollbar = ttk.Scrollbar(self.popup, orient=VERTICAL)
        self.popup_listbox = tk.Listbox(self.popup, height=6, exportselection=False, font=fonts.LISTBOX, yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.popup_listbox.yview)
        
        scrollbar.pack(side=RIGHT, fill=Y)
        self.popup_listbox.pack(side=LEFT, fill=BOTH, expand=YES)
        
        # Event bindings for Search UI
        self.sekousha_entry.bind("<KeyRelease>", self.on_sekousha_keypress)
        self.sekousha_entry.bind("<Down>", self.focus_popup_list)
        self.popup_listbox.bind("<ButtonRelease-1>", self.on_popup_select)
        self.popup_listbox.bind("<Return>", self.on_popup_select)
        
        # Intercept app clicks to dismiss the active dropdown menu frame
        self.winfo_toplevel().bind("<Button-1>", self.close_popup, add="+")

        # ── Category Checkboxes ────────────────────────────────────────
        cat_frame = ttk.Frame(self)
        cat_frame.pack(fill="x", pady=8)

        cat_label = ttk.Label(cat_frame, text="締め日を選択してください。", font=fonts.HEADER)
        cat_label.pack(anchor="w", padx=12, pady=(0, 8))

        checkbox_frame = ttk.Frame(cat_frame)
        checkbox_frame.pack(anchor="w", padx=12)

        for label in CATEGORIES:
            ttk.Checkbutton(
                checkbox_frame,
                bootstyle=INFO,
                text=label,
                variable=self.category_vars[label],
            ).pack(side=LEFT, padx=12)

        # ── Convert Button & Progress ──────────────────────────────────
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", padx=12, pady=20)

        self.convert_btn = ttk.Button(
            btn_frame, 
            text="エクセル出力", 
            bootstyle=INFO, 
            # width=20,
            command=self.run_conversion
        )
        self.convert_btn.pack(side=LEFT)

        self.progress = ttk.Progressbar(btn_frame, bootstyle=INFO, mode="indeterminate")
        self.progress.pack(side=LEFT, fill=X, expand=YES, padx=(12, 0))
        
    def toggle_soukatsu(self):
        if self.soukatsu_var.get():
            self.kouji_soukatsu_label.config(text="施工者：")
            
            # Remove Entry, display Combobox
            self.kouji_input_frame.grid_remove()
            self.entry_group.grid(row=1, column=1, sticky="EW", pady=(10,0))
            
            # Clear the focus out the kouji name
            self.kouji_var.set("")
            self.current_sekousha_id = None
        else:
            self.kouji_soukatsu_label.config(text="工事コード：")
            
            # Remove Combobox, display Entry
            self.entry_group.grid_remove()
            self.kouji_input_frame.grid(row=1, column=1, sticky="w", pady=(10,0), columnspan=2)
            
            # Bring back the name verification label
            self.kouji_name_label.config(text="", foreground="black")
            self.kouji_var.set("")
            self.current_sekousha_id = None
            
    def show_popup_below_entry(self, items_to_show):
        """Helper to dynamically populate, resize, and display the floating list panel."""
        self.popup_listbox.delete(0, END)
        for name in items_to_show:
            self.popup_listbox.insert(END, name)
            
        # Dynamically position below the entry layout group
        x = self.sekousha_entry.winfo_rootx()
        y = self.sekousha_entry.winfo_rooty() + self.sekousha_entry.winfo_height()
        
        # Calculate total width combining Entry width + Arrow Button width
        w = self.sekousha_entry.winfo_width()
        
        self.popup.geometry(f"{w}x130+{x}+{y}")
        self.popup.deiconify()
        self.popup.lift()
            
    def toggle_all_options(self):
        """Triggered by clicking the '▼' button. Shows the full unfiltered contractor list."""
        if self.popup.winfo_viewable():
            self.popup.withdraw()
        else:
            self.sekousha_entry.focus_set()
            self.show_popup_below_entry(self.sekousha_names)
            
    def on_sekousha_keypress(self, event):
        # Ignore Windows IME confirmation hooks (229) and execution signals
        if event.keycode == 229 or event.keysym in ("Return", "space", "Up", "Down", "Escape"):
            return
            
        typed_text = self.sekousha_entry.get().strip().lower()
        
        if not typed_text:
            self.popup.withdraw()
            self.current_sekousha_id = None
            return
            
        filtered = [name for name in self.sekousha_names if typed_text in name.lower()]
        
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
        
        self.sekousha_entry.delete(0, END)
        self.sekousha_entry.insert(0, selected_name)
        self.popup.withdraw()
        
        # Process programmatic cascade to template options lookup
        self.on_sekousha_selected(selected_name)
    
    def close_popup(self, event):
        # Check if the popup widget still exists in memory
        if not hasattr(self, 'popup') or not self.popup.winfo_exists():
            return

        # Keep popup open if clicking the dropdown button itself
        try:
            if "button" in str(event.widget).lower() and event.widget.cget("text") == "▼":
                return
        except:
            pass

        # Safely hide the popup only if the click was outside the entry group
        if event.widget != self.sekousha_entry and event.widget != self.popup_listbox:
            self.popup.withdraw()

    # --- Cascading UI Handlers ---
    def on_sekousha_selected(self, selected_name):
        # Locate item index match manually out of master list
        self.selected_sekousha = next((s for s in self.sekoushas if s['name'] == selected_name), None)
        
        if not self.selected_sekousha: 
            return
        
        self.current_sekousha_id = self.selected_sekousha['id']

    def handle_focus_out(self, event):
        kouji_id = self.kouji_var.get().strip()
        if kouji_id:
            try:
                name = self.kouji_service.get_kouji_name(kouji_id)
            except Exception as e:
                Messagebox.show_error(str(e), "エラー")
                name = None
                
            if name:
                self.kouji_code_valid = True
                self.kouji_name_label.config(
                    text=name, 
                    foreground="green"
                )
            else:
                self.kouji_code_valid = False
                self.kouji_name_label.config(
                    text="工事が見つかりません", 
                    foreground="red"
                )
        else:
            self.kouji_name_label.config(
                text="", 
                foreground="black"
            )

    def run_conversion(self):

        selected_categories = [CATEGORIES[label] for label, var in self.category_vars.items() if var.get()]

        if not selected_categories:
            Messagebox.show_error("出力する請求期間を選択してください。", "エラー")
            return

        seikyuu_ym = self.seikyuu_ym_var.get().strip()

        # sougou_flag = self.sougou_var.get()

        kouji_code = self.kouji_var.get().strip()

        if not seikyuu_ym:

            Messagebox.show_error(
                "請求年月を入力してください。",
                "エラー"
            )

            return

        if kouji_code and not self.kouji_code_valid:

            Messagebox.show_error(
                f"工事コード '{kouji_code}' の工事が見つかりません",
                "エラー"
            )

            return
        
        # Convert empty string code cleanly down to None for passing to ExportService 
        passed_kouji_code = kouji_code if kouji_code else None
        
        soukatsu_flag = self.soukatsu_var.get()
        passed_sekousha_code = self.current_sekousha_id if soukatsu_flag else None

        self.convert_btn.config(state="disabled")
        self.progress.start()

        def task():
            try:
                missing_templates, api_error = self.export_service.run(
                        selected_categories=selected_categories,
                        seikyuu_ym=seikyuu_ym,
                        # sougou_flag=sougou_flag,
                        kouji_code=passed_kouji_code,
                        soukatsu_flag=soukatsu_flag,
                        sekousha_code=passed_sekousha_code
                    )
                if missing_templates:
                    msg = "エクセル出力が完了しましたが、以下のテンプレートが見つかりませんでした:\n\n" + "\n".join(missing_templates)
                    if api_error:
                        msg += f"\n\nまた、更新APIの呼び出しに失敗しました:\n{api_error}"
                    self.after(0, lambda msg=msg: Messagebox.show_warning(msg, "警告"))
                elif api_error:
                    msg = f"エクセル出力は完了しましたが、更新APIの呼び出しに失敗しました:\n\n{api_error}"
                    self.after(0, lambda msg=msg: Messagebox.show_warning(msg, "API警告"))
                else:
                    self.after(0, lambda: Messagebox.show_info("エクセル出力が完了しました。", "完了"))
            except Exception as e:
                self.after(0, lambda e=e: Messagebox.show_error(str(e), "エラー"))
            finally:
                self.after(0, self.cleanup_ui)

        thread = threading.Thread(target=task, daemon=True)
        thread.start()

    def cleanup_ui(self):
        """Restores the UI state after conversion"""
        self.progress.stop()
        self.convert_btn.config(state="normal")
            