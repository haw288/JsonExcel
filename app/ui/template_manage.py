import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui import fonts
from ttkbootstrap.dialogs import Messagebox

from ui.widgets.searchable_combobox import SearchableCombobox
from services.template_service import TemplateService
from services.sekousha_service import SekoushaService
from models.template import Template

TEMPLATE_TYPES = ["請求書", "総括書"]


class ManageTemplatesScreen(ttk.Frame):
    def __init__(self, master, template_service: 'TemplateService', sekousha_service: 'SekoushaService', on_back):
        super().__init__(master, padding=20)
        self.template_service = template_service
        self.sekousha_service = sekousha_service
        self.on_back = on_back

        try:
            self.sekoushas: list = self.sekousha_service.get_all_sekoushas()
        except Exception as e:
            Messagebox.show_error(f"施工者リストの取得に失敗しました:\n{e}", "エラー")
            self.sekoushas = []

        self.sekousha_name_by_id = {s['id']: s['name'] for s in self.sekoushas}
        self.sekousha_names = [s['name'] for s in self.sekoushas]

        self.page_size = 10
        self.current_page = 0
        self.templates = []

        self.setup_ui()
        self.load_templates()

    def setup_ui(self):
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", padx=15)

        header_frame.columnconfigure(0, weight=1)
        header_frame.columnconfigure(1, weight=1)
        header_frame.columnconfigure(2, weight=1)

        ttk.Button(header_frame, text="⬅ 戻る", command=self.on_back, bootstyle="info").grid(row=0, column=0, sticky=W, padx=(0, 20))

        header_label = ttk.Label(header_frame, text="テンプレート管理", font=fonts.TITLE)
        header_label.grid(row=0, column=1, sticky="")

        ttk.Separator(self, bootstyle=INFO).pack(fill="x", padx=16, pady=15)

        self.table_container = ttk.LabelFrame(self, text="テンプレート一覧")
        self.table_container.pack(fill=BOTH, expand=YES, padx=10, pady=10)

        self.table_inner = ttk.Frame(self.table_container, padding=10)
        self.table_inner.pack(fill=BOTH, expand=YES)

        self.rows_frame = ttk.Frame(self.table_inner)
        self.rows_frame.pack(fill=BOTH, expand=YES)

        self.pagination_frame = ttk.Frame(self)
        self.pagination_frame.pack(fill=X, pady=10)

        self.prev_btn = ttk.Button(self.pagination_frame, text="前へ", command=self.prev_page, bootstyle=LINK)
        self.prev_btn.pack(side=LEFT)

        self.page_label = ttk.Label(self.pagination_frame, text="1/1 ページ")
        self.page_label.pack(side=LEFT, expand=YES)

        self.next_btn = ttk.Button(self.pagination_frame, text="次へ", command=self.next_page, bootstyle=LINK)
        self.next_btn.pack(side=RIGHT)

    def load_templates(self):
        try:
            self.templates = self.template_service.get_all_templates()
        except Exception as e:
            Messagebox.show_error(f"テンプレート一覧の取得に失敗しました:\n{e}", "エラー")
            self.templates = []

        self.current_page = 0
        self.render_page()

    def render_page(self):
        for widget in self.rows_frame.winfo_children():
            widget.destroy()

        if not self.templates:
            ttk.Label(self.rows_frame, text="登録されているテンプレートがありません。", font=fonts.LABEL_ITALIC).pack(pady=20)
            self.update_pagination_ui(0, 0)
            return

        self.rows_frame.columnconfigure(0, weight=2)
        self.rows_frame.columnconfigure(1, weight=3)
        self.rows_frame.columnconfigure(2, weight=1)
        self.rows_frame.columnconfigure(3, minsize=60)
        self.rows_frame.columnconfigure(4, minsize=70)
        self.rows_frame.columnconfigure(5, minsize=80)

        ttk.Label(self.rows_frame, text="施工者", font=fonts.TABLE_HEADER).grid(row=0, column=0, sticky=W, padx=5, pady=(0, 5))
        ttk.Label(self.rows_frame, text="ファイル名", font=fonts.TABLE_HEADER).grid(row=0, column=1, sticky=W, padx=5, pady=(0, 5))
        ttk.Label(self.rows_frame, text="様式種類", font=fonts.TABLE_HEADER).grid(row=0, column=2, sticky=W, padx=5, pady=(0, 5))
        ttk.Label(self.rows_frame, text="契約", font=fonts.TABLE_HEADER).grid(row=0, column=3, sticky=W, padx=5, pady=(0, 5))
        ttk.Label(self.rows_frame, text="操作", font=fonts.TABLE_HEADER).grid(row=0, column=4, columnspan=2, sticky=W, padx=5, pady=(0, 5))

        ttk.Separator(self.rows_frame, bootstyle=SECONDARY).grid(row=1, column=0, columnspan=6, sticky=EW, pady=(0, 10))

        start_idx = self.current_page * self.page_size
        end_idx = start_idx + self.page_size
        page_items = self.templates[start_idx:end_idx]

        for i, template in enumerate(page_items):
            grid_row = i + 2
            contractor_name = self.sekousha_name_by_id.get(template.sekousha_id, f"ID:{template.sekousha_id}")

            ttk.Label(self.rows_frame, text=contractor_name, wraplength=180).grid(row=grid_row, column=0, sticky=W, padx=5, pady=4)
            ttk.Label(self.rows_frame, text=template.file_name, wraplength=250).grid(row=grid_row, column=1, sticky=W, padx=5, pady=4)
            ttk.Label(self.rows_frame, text=template.type).grid(row=grid_row, column=2, sticky=W, padx=5, pady=4)
            ttk.Label(self.rows_frame, text="有効" if template.keiyaku_flag else "無効").grid(row=grid_row, column=3, sticky=W, padx=5, pady=4)

            ttk.Button(
                self.rows_frame, text="編集", bootstyle=(INFO, OUTLINE), width=6,
                command=lambda t=template: self.open_edit_dialog(t)
            ).grid(row=grid_row, column=4, sticky=W, padx=2, pady=4)

            ttk.Button(
                self.rows_frame, text="🗑 削除", bootstyle=(DANGER, OUTLINE), width=8,
                command=lambda t=template: self.confirm_delete(t)
            ).grid(row=grid_row, column=5, sticky=W, padx=2, pady=4)

        self.update_pagination_ui(len(self.templates), start_idx)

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
        if (self.current_page + 1) * self.page_size < len(self.templates):
            self.current_page += 1
            self.render_page()

    def open_edit_dialog(self, template):
        EditTemplateDialog(self, template, self.template_service, self.sekoushas, on_saved=self.load_templates)

    def confirm_delete(self, template):
        try:
            sheet_count, mapping_count = self.template_service.get_dependency_counts(template.id)
        except Exception as e:
            Messagebox.show_error(f"依存関係の確認に失敗しました:\n{e}", "エラー")
            return

        message = (
            "このテンプレートを削除しますか？\n"
            f"(シート: {sheet_count}件, マッピング: {mapping_count}件)\n"
            "この操作は元に戻せません。"
        )
        if Messagebox.okcancel(message, "削除の確認") != "OK":
            return

        try:
            self.template_service.delete_template(template.id, template.file_name)
            Messagebox.show_info("テンプレートを削除しました。", "成功")
            self.load_templates()
        except Exception as e:
            Messagebox.show_error(f"削除中にエラーが発生しました:\n{e}", "エラー")


class EditTemplateDialog(ttk.Toplevel):
    def __init__(self, parent, template: Template, template_service: 'TemplateService', sekoushas: list, on_saved):
        super().__init__(parent)
        self.title("テンプレート編集")
        self.resizable(False, False)

        self.template = template
        self.template_service = template_service
        self.sekoushas = sekoushas
        self.on_saved = on_saved
        self.old_file_name = template.file_name

        current_name = next((s['name'] for s in sekoushas if s['id'] == template.sekousha_id), "")
        self.selected_sekousha_id = template.sekousha_id

        form = ttk.Frame(self, padding=20)
        form.pack(fill=BOTH, expand=YES)

        form.columnconfigure(0, minsize=100)
        form.columnconfigure(1, minsize=260, weight=1)

        ttk.Label(form, text="施工者:", font=fonts.FORM_LABEL).grid(row=0, column=0, sticky=W, pady=8)
        self.sekousha_combo = SearchableCombobox(form, [s['name'] for s in sekoushas], on_select=self.on_sekousha_selected)
        self.sekousha_combo.grid(row=0, column=1, sticky=EW, pady=8)
        self.sekousha_combo.set(current_name)

        ttk.Label(form, text="ファイル名:", font=fonts.FORM_LABEL).grid(row=1, column=0, sticky=W, pady=8)
        self.file_name_var = ttk.StringVar(value=template.file_name)
        ttk.Entry(form, textvariable=self.file_name_var, bootstyle=INFO).grid(row=1, column=1, sticky=EW, pady=8)

        ttk.Label(form, text="様式種類:", font=fonts.FORM_LABEL).grid(row=2, column=0, sticky=W, pady=8)
        self.type_var = ttk.StringVar(value=template.type)
        ttk.Combobox(
            form, values=TEMPLATE_TYPES, textvariable=self.type_var, state="readonly", bootstyle=INFO
        ).grid(row=2, column=1, sticky=EW, pady=8)

        ttk.Label(form, text="契約:", font=fonts.FORM_LABEL).grid(row=3, column=0, sticky=W, pady=8)
        self.keiyaku_var = ttk.BooleanVar(value=bool(template.keiyaku_flag))
        ttk.Checkbutton(
            form, text="有効", variable=self.keiyaku_var, bootstyle="info-round-toggle"
        ).grid(row=3, column=1, sticky=W, pady=8)

        btn_frame = ttk.Frame(form)
        btn_frame.grid(row=4, column=0, columnspan=2, sticky=E, pady=(20, 0))
        ttk.Button(btn_frame, text="キャンセル", bootstyle="info-outline", command=self.destroy).pack(side=RIGHT, padx=5)
        ttk.Button(btn_frame, text="保存", bootstyle=INFO, command=self.save).pack(side=RIGHT, padx=5)

        self.grab_set()

    def on_sekousha_selected(self, name):
        match = next((s for s in self.sekoushas if s['name'] == name), None)
        if match:
            self.selected_sekousha_id = match['id']

    def save(self):
        new_file_name = self.file_name_var.get().strip()
        if not new_file_name:
            Messagebox.show_error("ファイル名を入力してください。", "エラー")
            return

        if not self.selected_sekousha_id:
            Messagebox.show_error("施工者を選択してください。", "エラー")
            return

        updated = Template(
            id=self.template.id,
            sekousha_id=self.selected_sekousha_id,
            file_name=new_file_name,
            keiyaku_flag=1 if self.keiyaku_var.get() else 0,
            type=self.type_var.get()
        )

        try:
            self.template_service.update_template(updated, self.old_file_name)
            Messagebox.show_info("テンプレートを更新しました。", "成功")
            self.destroy()
            self.on_saved()
        except Exception as e:
            Messagebox.show_error(f"更新中にエラーが発生しました:\n{e}", "エラー")
