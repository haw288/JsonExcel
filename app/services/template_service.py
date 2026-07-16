from pathlib import Path
from db.repositories.template_repository import TemplateRepository
from models.template import Template

class TemplateService:

    def __init__(self, config):
        self.config = config
        self.template_repo = TemplateRepository(config)

    def save_new_template(self, template: Template, sheets: list):
        return self.template_repo.save_template_with_sheets(template, sheets)

    def get_template_by_filename(self, filename: str):
        return self.template_repo.get_by_file_name(filename)

    def get_all_templates(self):
        return self.template_repo.get_all()

    def get_dependency_counts(self, template_id):
        return self.template_repo.get_dependency_counts(template_id)

    def _resolve_templates_dir(self) -> Path:
        """Mirrors the Path.cwd()-based resolution used by the template-add flow
        (app/ui/template_add.py) so the templates folder is found consistently."""
        templates_folder_path = self.config.get("paths", {}).get("templates", "templates")
        try:
            candidate = Path(templates_folder_path)
            if candidate.is_absolute():
                return candidate.resolve()
            return (Path.cwd() / templates_folder_path).resolve()
        except Exception:
            return (Path.cwd() / "templates").resolve()

    def update_template(self, template: Template, old_file_name: str):
        templates_dir = self._resolve_templates_dir()
        renamed = False

        if template.file_name != old_file_name:
            existing = self.template_repo.get_by_file_name(template.file_name)
            if existing and existing.id != template.id:
                raise Exception("このファイル名のテンプレートは既にデータベースに登録されています。")

            new_path = templates_dir / template.file_name
            if new_path.exists():
                raise Exception("テンプレートフォルダに同名のファイルが既に存在します。")

            old_path = templates_dir / old_file_name
            if old_path.exists():
                old_path.rename(new_path)
                renamed = True

        try:
            self.template_repo.update_template(template)
        except Exception:
            if renamed:
                (templates_dir / template.file_name).rename(templates_dir / old_file_name)
            raise

    def delete_template(self, template_id: int, file_name: str):
        # DB delete first (cascades to sheets/mappings) -- it's the source of truth,
        # so a missing physical file afterward is only logged, not raised.
        self.template_repo.delete_template(template_id)

        templates_dir = self._resolve_templates_dir()
        file_path = templates_dir / file_name
        try:
            file_path.unlink(missing_ok=True)
        except Exception as e:
            print(f"[WARN] Failed to delete template file {file_path}: {e}")