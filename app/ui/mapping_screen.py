import tkinter as tk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui import fonts
from ttkbootstrap.dialogs import Messagebox

from services.mapping_service import MappingService
from services.sekousha_service import SekoushaService

class MappingScreen(ttk.Frame):
    def __init__(self, master, mapping_service: 'MappingService', sekousha_service: 'SekoushaService', on_back, on_template_add):
        super().__init__(master, padding=20)
        self.mapping_service = mapping_service
        self.sekousha_service = sekousha_service
        self.on_back = on_back
        self.on_template_add = on_template_add
        
        try:
            self.sekoushas: list = self.sekousha_service.get_all_sekoushas()
        except Exception as e:
            Messagebox.show_error(f"施工者リストの取得に失敗しました:\n{e}", "エラー")
            self.sekoushas = []

        self.templates = []
        self.current_template = None
        self.sheets = []
        self.mappings = []
        
        # Track selected sekousha data tracking
        self.selected_sekousha = None
        self.sekousha_names = [s['name'] for s in self.sekoushas]
        
        # Pagination state
        self.page_size = 10
        self.current_page = 0
        
        self.json_keys = self.mapping_service.get_json_keys()
        self.json_key_by_id = {jk['id']: jk for jk in self.json_keys}
        self.label_to_json_key = {self.format_json_key_label(jk): jk for jk in self.json_keys}

        self.setup_ui()
        # self.load_first_sekousha()

    def setup_ui(self):
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", padx=15)
        
        header_frame.columnconfigure(0, weight=1)
        header_frame.columnconfigure(1, weight=1)
        header_frame.columnconfigure(2, weight=1)
        
        ttk.Button(header_frame, text="⬅ 戻る", command=self.on_back, bootstyle="info").grid(row=0, column=0, sticky=W, padx=(0, 20))
        
        header_label = ttk.Label(header_frame, text="マッピング設定", font=fonts.TITLE)
        header_label.grid(row=0, column=1, sticky="")
        
        template_btn = ttk.Button(header_frame, text="テンプレート追加", bootstyle=INFO, command=self.on_template_add)
        template_btn.grid(row=0, column=2, sticky=E)
        
        ttk.Separator(self, bootstyle=INFO).pack(fill="x", padx=16, pady=15)
        
        # --- Top Section: Template Selection & Back ---
        top_frame = ttk.Frame(self)
        top_frame.pack(fill=X, padx=15, pady=(0, 20))
        
        # --- Selector Container
        selector_container = ttk.Frame(top_frame)
        selector_container.pack(side=LEFT, fill=X, expand=YES)
        
        selector_container.columnconfigure(1, weight=1)

        ttk.Label(selector_container, text="施工者:", font=fonts.FORM_LABEL).grid(row=0, column=0, sticky=W, pady=(0,10))

        # --- Create a Mini-Frame to Glue the Entry and Dropdown Button Together ---
        entry_group = ttk.Frame(selector_container, width=50)
        entry_group.grid(row=0, column=1, sticky=EW, pady=(0,10))
        
        # --- Searchable Entry Component ---
        self.sekousha_entry = ttk.Entry(entry_group, bootstyle=INFO, font=fonts.LISTBOX)
        self.sekousha_entry.pack(side=LEFT, fill=X, expand=YES)
        
        # Dropdown arrow button (mimics the combobox arrow)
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
        
        ttk.Label(selector_container, text="エクセルテンプレート:", font=fonts.FORM_LABEL).grid(row=1, column=0, sticky=W)
        self.template_combo = ttk.Combobox(
            selector_container, 
            values=[t['name'] for t in self.templates],
            state="readonly",
            width=50
        )
        self.template_combo.grid(row=1, column=1, sticky=EW)
        self.template_combo.bind("<<ComboboxSelected>>", self.on_template_selected)

        # --- Middle Section: Mapping Table ---
        self.table_container = ttk.LabelFrame(self, text="マッピング")
        self.table_container.pack(fill=BOTH, expand=YES, padx=10, pady=10)
        
        # Inner frame for actual padding content
        self.table_inner = ttk.Frame(self.table_container, padding=10)
        self.table_inner.pack(fill=BOTH, expand=YES)
        
        self.rows_frame = ttk.Frame(self.table_inner)
        self.rows_frame.pack(fill=BOTH, expand=YES)

        # --- Pagination Controls ---
        self.pagination_frame = ttk.Frame(self)
        self.pagination_frame.pack(fill=X, pady=10)
        
        self.prev_btn = ttk.Button(self.pagination_frame, text="前へ", command=self.prev_page, bootstyle=LINK)
        self.prev_btn.pack(side=LEFT)
        
        self.page_label = ttk.Label(self.pagination_frame, text="1/1 ページ")
        self.page_label.pack(side=LEFT, expand=YES)
        
        self.next_btn = ttk.Button(self.pagination_frame, text="次へ", command=self.next_page, bootstyle=LINK)
        self.next_btn.pack(side=RIGHT)

        # --- Bottom Section: Action Buttons ----
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=X, pady=(20, 0))
        
        ttk.Button(btn_frame, text="行追加", command=self.add_row, bootstyle=INFO).pack(side=LEFT, padx=5)
        ttk.Button(btn_frame, text="保存", command=self.save_mappings, bootstyle=INFO).pack(side=RIGHT, padx=5)
        ttk.Button(btn_frame, text="キャンセル", command=self.cancel_changes, bootstyle="info-outline").pack(side=RIGHT, padx=5)

        self.render_page()
       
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
            
        self.templates = self.mapping_service.get_templates_by_sekousha(self.selected_sekousha['id'])
        
        self.template_combo['values'] = [t['name'] for t in self.templates]
        self.template_combo.set('')
        
        self.current_template = None
        self.sheets = []
        self.mappings = []
        self.current_page = 0
        self.render_page()

        if self.templates:
            self.template_combo.current(0)
            self.on_template_selected(None)

    def on_template_selected(self, event):
        idx = self.template_combo.current()
        if idx < 0: return
        
        self.current_template = self.templates[idx]
        self.sheets = self.mapping_service.get_sheets_for_template(self.current_template['id'])
        db_mappings = self.mapping_service.get_mappings_for_template(self.current_template['id'])
        
        self.mappings = [dict(m) for m in db_mappings]
        self.current_page = 0
        self.render_page()

    def render_page(self):
        for widget in self.rows_frame.winfo_children():
            widget.destroy()
            
        # Refactored condition to evaluate current selection object state
        if not self.selected_sekousha or self.sekousha_entry.get() != self.selected_sekousha['name']:
            ttk.Label(self.rows_frame, text="施工者を選択してください。", font=fonts.LABEL_ITALIC).pack(pady=20)
            self.update_pagination_ui(0, 0)
            return

        if not self.current_template:
            ttk.Label(self.rows_frame, text="テンプレートを選択してください。", font=fonts.LABEL_ITALIC).pack(pady=20)
            self.update_pagination_ui(0, 0)
            return
            
        if not self.mappings:
            ttk.Label(self.rows_frame, text="このテンプレートには項目の対応関係が設定されていません。", font=fonts.LABEL_ITALIC).pack(pady=20)
            self.update_pagination_ui(0, 0)
            return

        self.rows_frame.columnconfigure(0, weight=2)
        self.rows_frame.columnconfigure(1, weight=1)
        self.rows_frame.columnconfigure(2, weight=2)
        self.rows_frame.columnconfigure(3, minsize=110)
        self.rows_frame.columnconfigure(4, minsize=40)

        # Header Row
        ttk.Label(self.rows_frame, text="ワークシート", font=fonts.TABLE_HEADER).grid(row=0, column=0, sticky=EW, padx=5, pady=(0, 5))
        ttk.Label(self.rows_frame, text="セル (複数: A1,B5,C2)", font=fonts.TABLE_HEADER).grid(row=0, column=1, sticky=EW, padx=(8,0), pady=(0, 5))
        ttk.Label(self.rows_frame, text="項目", font=fonts.TABLE_HEADER).grid(row=0, column=2, sticky=EW, padx=5, pady=(0, 5))
        ttk.Label(self.rows_frame, text="配列(何番目)", font=fonts.TABLE_HEADER).grid(row=0, column=3, sticky=EW, padx=5, pady=(0, 5))

        # Separator
        ttk.Separator(self.rows_frame, bootstyle=SECONDARY).grid(row=1, column=0, columnspan=5, sticky=EW, pady=(0, 10))

        start_idx = self.current_page * self.page_size
        end_idx = start_idx + self.page_size
        page_mappings = self.mappings[start_idx:end_idx]
        
        sheet_names = [s['sheet_name'] for s in self.sheets]

        for i, mapping in enumerate(page_mappings):
            row_idx = start_idx + i
            grid_row = i + 2
            
            # Sheet Combobox
            s_name = self.get_sheet_name(mapping['sheet_id'])
            s_var = ttk.StringVar(value=s_name)
            s_combo = ttk.Combobox(self.rows_frame, bootstyle=INFO, values=sheet_names, textvariable=s_var, state="readonly")
            s_combo.grid(row=grid_row, column=0, sticky=EW, padx=5, pady=2)
            s_combo.bind("<<ComboboxSelected>>", lambda e, idx=row_idx, var=s_var: self.update_mapping_field(idx, 'sheet_id', self.get_sheet_id(var.get())))

            # Cell Entry (supports comma-separated cells for predefined array mapping)
            cell_value = mapping.get('cell_array') or mapping['cell']
            c_var = ttk.StringVar(value=cell_value)
            c_entry = ttk.Entry(self.rows_frame, bootstyle=INFO, textvariable=c_var)
            c_entry.grid(row=grid_row, column=1, sticky=EW, pady=2)
            c_entry.bind("<FocusOut>", lambda e, idx=row_idx, var=c_var, kotei=mapping.get('is_kotei'): self.handle_cell_focus_out(idx, var.get(), kotei))

            # Json Key (Combobox) or Kotei Koumoku (Entry)
            is_array_field = False
            if mapping.get('is_kotei'):
                k_var = ttk.StringVar(value=mapping.get('kotei_koumoku', ''))
                k_entry = ttk.Entry(self.rows_frame, bootstyle=INFO, textvariable=k_var)
                k_entry.grid(row=grid_row, column=2, sticky=EW, padx=5, pady=2)
                k_entry.bind("<FocusOut>", lambda e, idx=row_idx, var=k_var: self.update_mapping_field(idx, 'kotei_koumoku', var.get()))
            else:
                jk_record = self.json_key_by_id.get(mapping.get('json_key_id'))
                is_array_field = bool(jk_record and jk_record.get('array_source'))

                jk_names = [self.format_json_key_label(jk) for jk in self.get_visible_json_keys()]
                jk_var = ttk.StringVar(value=self.format_json_key_label(jk_record) if jk_record else mapping.get('description', ''))
                jk_combo = ttk.Combobox(self.rows_frame, values=jk_names, bootstyle=INFO, textvariable=jk_var, state="readonly")
                jk_combo.grid(row=grid_row, column=2, sticky=EW, padx=5, pady=2)
                jk_combo.bind("<<ComboboxSelected>>", lambda e, idx=row_idx, var=jk_var: self.on_json_key_selected(idx, var.get()))

            # Array Index (配列: which Seikyuusho_SDT-style item this row targets; blank = all items)
            arr_display = "" if mapping.get('array_index') is None else str(mapping['array_index'] + 1)
            arr_var = ttk.StringVar(value=arr_display if is_array_field else "")
            arr_combo = ttk.Combobox(
                self.rows_frame,
                values=["全て"] + [str(n) for n in range(1, 21)],
                textvariable=arr_var,
                bootstyle=INFO,
                width=8
            )
            arr_combo.grid(row=grid_row, column=3, sticky=EW, padx=5, pady=2)
            if is_array_field:
                if not arr_var.get():
                    arr_var.set("全て")
            else:
                arr_combo.configure(state="disabled")
            arr_combo.bind("<<ComboboxSelected>>", lambda e, idx=row_idx, var=arr_var: self.update_array_index(idx, var.get()))
            arr_combo.bind("<FocusOut>", lambda e, idx=row_idx, var=arr_var: self.update_array_index(idx, var.get()))

            # Delete Button
            ttk.Button(self.rows_frame, text="🗑", bootstyle=(DANGER, OUTLINE), width=3, command=lambda idx=row_idx: self.remove_row(idx)).grid(row=grid_row, column=4, sticky=E, padx=5, pady=2)

        self.update_pagination_ui(len(self.mappings), start_idx)
        
    def handle_cell_focus_out(self, idx, cell_value: str, is_kotei=False):
        normalized_value = cell_value.strip()

        if is_kotei:
            if "," in normalized_value or self.mappings[idx].get('cell_array'):
                Messagebox.show_error(
                    "固定項目に「複数セルのマッピング」はできません。\n単一のセル（例: A2）を入力してください。",
                    "入力エラー"
                )
                self.update_mapping_field(idx, 'cell', normalized_value)
                self.update_mapping_field(idx, 'cell_array', None)
                return

            self.update_mapping_field(idx, 'cell', normalized_value)
            self.update_mapping_field(idx, 'cell_array', None)
            return

        if "," in normalized_value:
            array_cells = [c.strip() for c in normalized_value.split(',') if c.strip()]
            self.update_mapping_field(idx, 'cell_array', ",".join(array_cells) if array_cells else None)
            self.update_mapping_field(idx, 'cell', array_cells[0] if array_cells else '')
            return

        self.update_mapping_field(idx, 'cell', normalized_value)
        self.update_mapping_field(idx, 'cell_array', None)

    def validate_mappings(self, mappings_list):
        for m in mappings_list:
            if m.get('is_kotei'):
                cell = (m.get('cell') or '').replace(" ", "")
                if "," in cell or (m.get('cell_array') and m['cell_array'].strip()):
                    raise Exception(
                        "\n固定項目に「複数セルのマッピング」はできません。\n単一のセル（例: A2）を入力してください。"
                    )

            if not m.get('sheet_id') or not (m.get('cell') or m.get('cell_array')):
                raise Exception("すべてのマッピングでシートとセルを指定してください。")

            if m.get('array_index') is not None:
                jk = self.json_key_by_id.get(m.get('json_key_id'))
                if not jk or not jk.get('array_source'):
                    raise Exception("「配列(何番目)」は配列項目にのみ指定できます。")

    def get_visible_json_keys(self):
        """json_keys tagged for a different document_type than the selected
        template's type are hidden from the dropdown (e.g. 総括書-only keys
        don't clutter a 請求書 template's picker, and vice versa).
        document_type NULL means the key is shared/used by both."""
        if not self.current_template:
            return self.json_keys

        template_type = self.current_template.get('type')
        return [
            jk for jk in self.json_keys
            if jk.get('document_type') is None or jk.get('document_type') == template_type
        ]

    def format_json_key_label(self, jk):
        """Nested (array) json keys are tagged so they're visually distinct in the dropdown."""
        if jk.get('array_source'):
            return f"{jk['description']} 【{jk['array_source']}】"
        return jk['description']

    def get_sheet_name(self, sheet_id):
        for s in self.sheets:
            if s['id'] == sheet_id:
                return s['sheet_name']
        return ""

    def get_sheet_id(self, sheet_name):
        for s in self.sheets:
            if s['sheet_name'] == sheet_name:
                return s['id']
        return None

    def update_mapping_field(self, idx, field, val):
        self.mappings[idx][field] = val

    def on_json_key_selected(self, idx, label):
        jk = self.label_to_json_key.get(label)
        if not jk:
            return

        self.mappings[idx]['json_key_id'] = jk['id']
        self.mappings[idx]['description'] = jk['description']

        # Switching away from an array-sourced key clears any leftover array_index
        if not jk.get('array_source'):
            self.mappings[idx]['array_index'] = None

        # Re-render so the 配列(何番目) control enables/disables to match the new key
        self.render_page()

    def update_array_index(self, idx, value):
        normalized = (value or "").strip()

        if normalized == "" or normalized == "全て":
            self.mappings[idx]['array_index'] = None
            return

        if not normalized.isdigit() or int(normalized) < 1:
            Messagebox.show_error("「配列(何番目)」には1以上の数字か「全て」を指定してください。", "入力エラー")
            self.mappings[idx]['array_index'] = None
            return

        # UI is 1-based ("1番目"); stored 0-based to index directly into the array
        self.mappings[idx]['array_index'] = int(normalized) - 1

    def update_pagination_ui(self, total_items, current_start):
        total_pages = (total_items + self.page_size - 1) // self.page_size if total_items > 0 else 1
        self.page_label.config(text=f"Page {self.current_page + 1} of {max(1, total_pages)}")
        self.prev_btn.config(state=NORMAL if self.current_page > 0 else DISABLED)
        self.next_btn.config(state=NORMAL if (self.current_page + 1) < total_pages else DISABLED)

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.render_page()

    def next_page(self):
        if (self.current_page + 1) * self.page_size < len(self.mappings):
            self.current_page += 1
            self.render_page()

    def add_row(self):
        if not self.current_template:
            Messagebox.show_error("先にテンプレートを選択してください。", "エラー")
            return
            
        is_kotei = Messagebox.show_question(
            "固定項目を追加しますか？",
            "項目の追加",
            buttons=["いいえ:secondary", "はい:info"],
            localize=False) == "はい"

        default_sheet_id = self.sheets[0]['id'] if self.sheets else None
        
        if is_kotei:
            self.mappings.append({
                'template_id': self.current_template['id'],
                'sheet_id': default_sheet_id,
                'cell': '',
                'json_key_id': None,
                'description': '',
                'kotei_koumoku': '',
                'cell_array': '',
                'is_kotei': True,
                'array_index': None
            })
        else:
            visible_keys = self.get_visible_json_keys()
            if not visible_keys:
                Messagebox.show_warning("データベースに項目が登録されていません。先に登録してください。", "項目なし")
                return

            default_jk = visible_keys[0]

            self.mappings.append({
                'template_id': self.current_template['id'],
                'sheet_id': default_sheet_id,
                'cell': '',
                'json_key_id': default_jk['id'],
                'description': default_jk['description'],
                'kotei_koumoku': None,
                'cell_array': '',
                'is_kotei': False,
                'array_index': None
            })
        
        # Go to last page
        total_items = len(self.mappings)
        self.current_page = (total_items - 1) // self.page_size
        self.render_page()

    def remove_row(self, idx):
        if Messagebox.show_question(
            "このマッピング行を削除しますか？",
            "削除の確認",
            buttons=["キャンセル:secondary", "OK:info"],
            localize=False) == "OK":
            self.mappings.pop(idx)
            if self.current_page > 0 and self.current_page * self.page_size >= len(self.mappings):
                self.current_page -= 1
            self.render_page()

    def save_mappings(self):
        if not self.current_template:
            return

        try:
            self.validate_mappings(self.mappings)
            self.mapping_service.save_mappings(self.current_template['id'], self.mappings)
            Messagebox.show_info("マッピングを正常に保存しました。", "成功")
        except Exception as e:
            Messagebox.show_error(f"保存中にエラーが発生しました: {str(e)}", "エラー")

    def cancel_changes(self):
        if Messagebox.show_question(
            "未保存の変更を破棄しますか？",
            "確認",
            buttons=["キャンセル:secondary", "OK:info"],
            localize=False) == "OK":
            self.on_template_selected(None)
