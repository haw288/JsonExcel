import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui import fonts
from tkinter import filedialog
from ttkbootstrap.dialogs import Messagebox
from ttkbootstrap.widgets.scrolled import ScrolledFrame
from pathlib import Path
import openpyxl
import shutil
from services.template_service import TemplateService
from services.sekousha_service import SekoushaService
from models.template import Template

class TemplateAddScreen(ttk.Frame):
    def __init__(self, master, template_service: 'TemplateService', sekousha_service: 'SekoushaService', on_back, on_manage_templates=None):
        super().__init__(master, padding=20)
        self.on_back = on_back
        self.on_manage_templates = on_manage_templates
        self.template_service = template_service
        self.sekousha_service = sekousha_service
        
        self.template_name_var = ttk.StringVar(value="")
        self.selected_file_path = ttk.StringVar(value="")
        self.selected_file_name =  ttk.StringVar(value="")

        self.keiyaku_var = ttk.BooleanVar(value=False)
        self.template_type_var = ttk.StringVar(value="")
        self.sheets = []    
        
        try:
            self.sekoushas: list = self.sekousha_service.get_all_sekoushas()
        except Exception as e:
            Messagebox.show_error(f"施工者リストの取得に失敗しました:\n{e}", "エラー")
            self.sekoushas = []

        self.current_sekousha_id = None
        self.selected_sekousha = None
        self.sekousha_names = [s['name'] for s in self.sekoushas]

        self.setup_ui()

    def setup_ui(self):
        # ── Header ──────────────────────────────────────────────────────
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", padx=15)
        
        header_frame.columnconfigure(0, weight=1)
        header_frame.columnconfigure(1, weight=1)
        header_frame.columnconfigure(2, weight=1)
        
        ttk.Button(header_frame, text="⬅ 戻る", command=self.on_back, bootstyle="info").grid(row=0, column=0, sticky=W, padx=(0, 20))
        
        header_label = ttk.Label(header_frame, text="新規テンプレート追加", font=fonts.TITLE)
        header_label.grid(row=0, column=1, sticky="")

        if self.on_manage_templates:
            manage_btn = ttk.Button(header_frame, text="テンプレート管理", bootstyle=INFO, command=self.on_manage_templates)
            manage_btn.grid(row=0, column=2, sticky=E)

        ttk.Separator(self, bootstyle=INFO).pack(fill="x", padx=16, pady=15)

        # --- Main Form Container ---
        form_container = ttk.Frame(self)
        form_container.pack(fill=X, expand=YES, padx=50)
        
        form_container.columnconfigure(0, minsize=200)
        form_container.columnconfigure(1, minsize=500, weight=1)
        
        ttk.Label(form_container, text="新規テンプレートファイル：", font=fonts.FORM_LABEL).grid(row=0, column=0, sticky=W, pady=10)
        
        file_entry_frame = ttk.Frame(form_container)
        file_entry_frame.grid(row=0, column=1, sticky=EW, pady=10)
        
        self.file_path_entry = ttk.Entry(file_entry_frame, bootstyle=INFO, textvariable=self.selected_file_path, state="readonly")
        self.file_path_entry.pack(side=LEFT, fill=X, expand=YES)
        
        browse_btn = ttk.Button(file_entry_frame, text="選択💾", bootstyle=INFO, command=self.browse_file)
        browse_btn.pack(side=LEFT)
        
        ttk.Label(form_container, text="テンプレート名：", font=fonts.FORM_LABEL).grid(row=1, column=0, sticky=W, pady=10)
        ttk.Entry(form_container, bootstyle=INFO, textvariable=self.template_name_var, state=READONLY).grid(row=1, column=1, sticky=EW, pady=10)

        ttk.Label(form_container, text="施工者:", font=fonts.FORM_LABEL).grid(row=2, column=0, sticky=W, pady=10)
        
        entry_group = ttk.Frame(form_container, width=60)
        entry_group.grid(row=2, column=1, sticky=EW, pady=10)
        
        self.sekousha_entry = ttk.Entry(entry_group, bootstyle=INFO, font=fonts.LISTBOX)
        self.sekousha_entry.pack(side=LEFT, fill=X, expand=YES)
        
        dropdown_btn = ttk.Button(entry_group, text="▼", bootstyle=(INFO, LINK), command=self.toggle_all_options)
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
        
        ttk.Label(form_container, text="様式種類：", font=fonts.FORM_LABEL).grid(row=3, column=0, sticky=W, pady=10)
        self.template_type_combo = ttk.Combobox(
            form_container,
            values=["請求書", "総括書"],
            textvariable=self.template_type_var,
            state="readonly",
            bootstyle=INFO
        )
        self.template_type_combo.grid(row=3, column=1, sticky=W, pady=10)
        self.template_type_combo.bind("<<ComboboxSelected>>", self.on_template_type_selected)
        
        ttk.Label(form_container, text="契約：", font=fonts.FORM_LABEL).grid(row=4, column=0, columnspan=2, sticky=W, pady=10)
        self.keiyaku_toggle = ttk.Checkbutton(
            form_container, 
            text="有効", 
            variable=self.keiyaku_var,
            bootstyle="info-round-toggle"
        )
        self.keiyaku_toggle.grid(row=4, column=1, columnspan=2, sticky=W, pady=10)

        # ── Footer (Action Buttons) ──────────────────────────────────
        bottom_frame = ttk.Frame(self)
        bottom_frame.pack(fill=X, side=BOTTOM, pady=20)
        
        ttk.Button(
            bottom_frame, 
            text="保存", 
            bootstyle=INFO, 
            width=10,
            command=self.save_template
        ).pack(side=RIGHT, padx=50)

        # Sheets List Section (Mapped to look like MappingScreen)
        self.table_container = ttk.LabelFrame(self, text="ワークシート設定")
        self.table_container.pack(fill=BOTH, expand=YES, padx=10, pady=20)
        
        self.table_inner = ttk.Frame(self.table_container, padding=10)
        self.table_inner.pack(fill=BOTH, expand=YES)

        # Table Header
        table_header = ttk.Frame(self.table_inner)
        table_header.pack(fill=X, pady=5)

        # Configure columns for the header
        table_header.columnconfigure(0, weight=1)
        table_header.columnconfigure(1, minsize=120) # Operation column
        table_header.columnconfigure(2, minsize=120) # Status column

        ttk.Label(table_header, text="ワークシート名", font=fonts.TABLE_HEADER).grid(row=0, column=0, sticky=W, padx=5)
        ttk.Label(table_header, text="操作", font=fonts.TABLE_HEADER).grid(row=0, column=1, sticky=W, padx=(8,0))
        ttk.Label(table_header, text="ステータス", font=fonts.TABLE_HEADER).grid(row=0, column=2, sticky=W, padx=5)
        
        ttk.Separator(self.table_inner, bootstyle=SECONDARY).pack(fill=X, pady=5)

        # This is where the rows will go
        self.sheet_list_frame = ScrolledFrame(self.table_inner, autohide=True)
        self.sheet_list_frame.pack(fill=BOTH, expand=YES)

        self.render_sheets()
        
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

    def render_sheets(self):
        # Clear existing rows
        for widget in self.sheet_list_frame.winfo_children():
            widget.destroy()

        if not self.sheets:
            ttk.Label(self.sheet_list_frame, text="シートが見つかりません", font=fonts.LABEL_ITALIC).pack(pady=20)
            return

        for idx, sheet in enumerate(self.sheets):
            row = ttk.Frame(self.sheet_list_frame)
            row.pack(fill=X, pady=2)

            # Match the column weights of the header
            row.columnconfigure(0, weight=1)
            row.columnconfigure(1, minsize=120)
            row.columnconfigure(2, minsize=120)

            # Sheet Name
            ttk.Label(row, text=sheet["sheet_name"], wraplength=300).grid(row=0, column=0, sticky=W, padx=5)

            # Delete Button
            ttk.Button(
                row, 
                text="🗑 削除",
                compound=LEFT,
                bootstyle=(DANGER, LINK),
                command=lambda i=idx: self.delete_sheet(i)
            ).grid(row=0, column=1, sticky=W)

            # Checkbox
            cb = ttk.Checkbutton(
                row, 
                text="有効", 
                variable=sheet["is_active"],
                bootstyle="info-round-toggle"
            )
            cb.grid(row=0, column=2, sticky=W, padx=5)

    def browse_file(self):
        
        file_filters = [
            ("Excel Files", "*.xlsx;*.xlsm"),  # This shows BOTH at the same time
            ("Excel Workbook (*.xlsx)", "*.xlsx"),
            ("Excel Macro-Enabled (*.xlsm)", "*.xlsm"),
            ("All Files", "*.*")
        ]
        
        path = filedialog.askopenfilename(filetypes=file_filters)
        
        if path:
            try:
                # Load the workbook
                wb = openpyxl.load_workbook(path, read_only=True)
                sheet_names = wb.sheetnames
                wb.close() # Always close read_only workbooks

                # Set the full path
                self.selected_file_path.set(path)
                # Extract only the filename
                file_name = Path(path).name
                self.selected_file_name.set(file_name)
                self.template_name_var.set(file_name)

                # 3. Transform sheet names into the format used by render_sheets
                self.sheets = [
                    {"sheet_name": name, "is_active": ttk.BooleanVar(value=FALSE)} 
                    for name in sheet_names
                ]

                # Refresh the UI table
                self.render_sheets()

            except Exception as e:
                Messagebox.show_error(f"ファイルを開けませんでした: {e}", "エラー")

    def delete_sheet(self, index):
        if Messagebox.yesno("このシートを削除しますか？", "確認") == "Yes":
            self.sheets.pop(index)
            self.render_sheets()
            
    def on_template_type_selected(self, event):
        selected_type = self.template_type_var.get()
        if selected_type == "総括書":
            self.keiyaku_toggle.state(["disabled"])
            self.keiyaku_var.set(False)
        else:
            self.keiyaku_toggle.state(["!disabled"])

    def save_template(self):
        # Validation
        template_name = self.template_name_var.get().strip()
        if not template_name:
            Messagebox.show_error("テンプレート名を入力してください。", "エラー")
            return

        if not self.current_sekousha_id:
            Messagebox.show_error("施工者を選択してください。", "エラー")
            return

        if not self.sheets:
            Messagebox.show_error("ワークシートが見つかりません。", "エラー")
            return

        template_type = self.template_type_var.get().strip()
        if template_type not in ("総括書", "請求書"):
            Messagebox.show_error("テンプレートの様式種類を選択してください。", "エラー")
            return

        # Convert boolean state to 1 or 0 integer values for the DB
        keiyaku_int = 1 if self.keiyaku_var.get() else 0

        # Save to DB
        try:
            new_template = Template(
                id=None, # Will be set by DB
                sekousha_id=self.current_sekousha_id,
                file_name=self.selected_file_name.get() or template_name,
                keiyaku_flag=keiyaku_int,
                type=template_type
            )

            # Determine templates directory from the app config.
            templates_folder_path = self.template_service.config.get("paths", {}).get("templates", "templates")

            try:
                candidate = Path(templates_folder_path)
                if candidate.is_absolute():
                    templates_dir = candidate.resolve()
                else:
                    templates_dir = (Path.cwd() / templates_folder_path).resolve()
            except Exception:
                templates_dir = (Path.cwd() / "templates").resolve()

            templates_dir.mkdir(parents=True, exist_ok=True)

            # If a file was selected, copy it into templates directory when needed
            selected_path_str = self.selected_file_path.get().strip()
            dest_file_name = self.selected_file_name.get() or template_name

            # Check the database for an existing template record with this file name.
            # If it exists, abort before copying or saving.
            existing_template = self.template_service.get_template_by_filename(dest_file_name)
            if existing_template:
                warn_fn = getattr(Messagebox, "show_warning", Messagebox.show_error)
                warn_fn("このファイル名のテンプレートは既にデータベースに登録されています。", "警告")
                return

            if selected_path_str:
                orig_path = Path(selected_path_str)
                if not orig_path.exists():
                    Messagebox.show_error("選択したファイルが見つかりません。", "エラー")
                    return

                # If file is already in templates folder, no copy needed
                try:
                    orig_parent = orig_path.resolve().parent
                except Exception:
                    orig_parent = orig_path.parent

                if orig_parent != templates_dir.resolve():
                    dest_path = templates_dir / orig_path.name

                    # If a file with same name exists in templates folder, abort copy and warn
                    if dest_path.exists():
                        warn_fn = getattr(Messagebox, "show_warning", Messagebox.show_error)
                        warn_fn("テンプレートフォルダに同名のファイルが既に存在します。コピーを中止しました。", "警告")
                        return

                    try:
                        shutil.copy2(str(orig_path), str(dest_path))
                        dest_file_name = dest_path.name
                        # update UI state to reflect new location/name
                        self.selected_file_path.set(str(dest_path))
                        self.selected_file_name.set(dest_path.name)
                    except Exception as e:
                        Messagebox.show_error(f"ファイルのコピーに失敗しました: {e}", "エラー")
                        return

            # Convert BooleanVars to plain values for the service
            sheets_data = [{**s, "is_active": s["is_active"].get()} for s in self.sheets]

            # Use the destination file name when saving the template record
            new_template.file_name = dest_file_name
            self.template_service.save_new_template(new_template, sheets_data)

            Messagebox.show_info("テンプレートが正常に保存されました。", "成功")
            self.on_back() # Go back to the list screen

        except Exception as e:
            Messagebox.show_error(f"保存中にエラーが発生しました: {e}", "エラー")