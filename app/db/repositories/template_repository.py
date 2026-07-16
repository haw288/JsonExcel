from db.db_utils import execute_query, transaction
from models.template import Template

class TemplateRepository:

    def __init__(self, config):
        self.config = config

    def get_by_sekousha_id(self, sekousha_id):
        query = """
            SELECT template_id, sekousha_id, file_name, keiyaku_flag, type
            FROM templates
            WHERE sekousha_id = %s
        """
        rows = execute_query(self.config, query, (str(sekousha_id),), fetch=True)
        return [Template(*row) for row in rows]

    def get_by_sekousha_id_and_keiyaku(self, sekousha_id, keiyaku_flag, template_type):
        query = """
            SELECT template_id, sekousha_id, file_name, keiyaku_flag, type
            FROM templates
            WHERE sekousha_id = %s and keiyaku_flag = %s and type = %s
        """
        rows = execute_query(self.config, query, (str(sekousha_id), keiyaku_flag, template_type), fetch=True)
        return [Template(*row) for row in rows]

    def get_by_sekousha_id_and_type(self, sekousha_id, template_type):
        query = """
            SELECT template_id, sekousha_id, file_name, keiyaku_flag, type
            FROM templates
            WHERE sekousha_id = %s and type = %s
        """
        rows = execute_query(self.config, query, (str(sekousha_id), template_type), fetch=True)
        return [Template(*row) for row in rows]

    def get_by_file_name(self, file_name: str):
        query = """
            SELECT template_id, sekousha_id, file_name, keiyaku_flag, type
            FROM templates
            WHERE file_name = %s
        """
        row = execute_query(self.config, query, (file_name,), fetch_one=True)
        return Template(*row) if row else None

    def get_all(self):
        query = "SELECT template_id, sekousha_id, file_name, keiyaku_flag, type FROM templates"
        rows = execute_query(self.config, query, fetch=True)
        return [Template(*row) for row in rows]

    def get_sheets_by_template(self, template_id):
        query = "SELECT sheet_id, sheet_name FROM sheets WHERE template_id = %s AND is_active = true"
        rows = execute_query(self.config, query, (template_id,), fetch=True)
        # Returning as dicts because the UI logic iterates over keys like ['sheet_name']
        return [{'id': r[0], 'sheet_name': r[1]} for r in rows]

    def save_template(self, template: Template):
        """Saves template and returns the generated id"""
        query = "INSERT INTO templates (sekousha_id, file_name, keiyaku_flag, type) VALUES (%s, %s, %s, %s) RETURNING template_id"
        row = execute_query(self.config, query, (str(template.sekousha_id), template.file_name, template.keiyaku_flag, template.type), fetch_one=True)
        return row[0] if row else None

    def save_sheets(self, template_id, sheets: list):
        """Saves multiple sheets for a template"""
        if not sheets:
            return
            
        query = "INSERT INTO sheets (template_id, sheet_name, is_active) VALUES (%s, %s, %s)"
        [execute_query(self.config, query, (template_id, sheet['sheet_name'], sheet['is_active'])) for sheet in sheets]

    def save_template_with_sheets(self, template: Template, sheets: list):
        """Atomic operation to save template and its sheets"""
        with transaction(self.config):
            template_id = self.save_template(template)
            self.save_sheets(template_id, sheets)
            return template_id

    def update_template(self, template: Template):
        query = """
            UPDATE templates
            SET sekousha_id = %s, file_name = %s, keiyaku_flag = %s, type = %s
            WHERE template_id = %s
        """
        execute_query(self.config, query, (str(template.sekousha_id), template.file_name, template.keiyaku_flag, template.type, template.id))

    def delete_template(self, template_id):
        """Deletes the template row; sheets and mappings cascade at the DB level."""
        query = "DELETE FROM templates WHERE template_id = %s"
        execute_query(self.config, query, (template_id,))

    def get_dependency_counts(self, template_id):
        """Returns (sheet_count, mapping_count) for a template, used to warn before delete."""
        query = """
            SELECT COUNT(DISTINCT s.sheet_id), COUNT(m.mapping_id)
            FROM sheets s
            LEFT JOIN mappings m ON m.sheet_id = s.sheet_id
            WHERE s.template_id = %s
        """
        row = execute_query(self.config, query, (template_id,), fetch_one=True)
        return (row[0], row[1]) if row else (0, 0)