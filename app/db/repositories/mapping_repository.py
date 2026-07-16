from db.db_utils import execute_query
from models.mapping import Mapping

class MappingRepository:

    def __init__(self, config):
        self.config = config

    def get_by_template(self, template_id: int):
        query = """
            SELECT
                m.mapping_id,
                m.sheet_id,
                s.sheet_name,
                m.cell,
                j.json_key_id,
                j.key_name,
                j.description,
                m.cell_array,
                m.kotei_koumoku,
                m.array_index,
                j.array_source
            FROM mappings m
            JOIN sheets s ON m.sheet_id = s.sheet_id
            LEFT JOIN json_keys j ON m.json_key_id = j.json_key_id
            WHERE s.template_id = %s
            ORDER BY m.mapping_id ASC
        """
        rows = execute_query(self.config, query, (template_id,), fetch=True)
        return [Mapping(*row) for row in rows]

    def get_all_json_keys(self):
        query = "SELECT json_key_id, key_name, description, array_source, document_type FROM json_keys"
        rows = execute_query(self.config, query, fetch=True)
        return [{'id': r[0], 'key_name': r[1], 'description': r[2], 'array_source': r[3], 'document_type': r[4]} for r in rows]

    def delete_by_template(self, template_id):
        query = """
            DELETE FROM mappings
            WHERE sheet_id IN (SELECT sheet_id FROM sheets WHERE template_id = %s)
        """
        execute_query(self.config, query, (template_id,))

    def insert_mapping(self, sheet_id, cell, json_key_id, cell_array=None, kotei_koumoku=None, array_index=None):
        query = "INSERT INTO mappings (sheet_id, cell, json_key_id, cell_array, kotei_koumoku, array_index) VALUES (%s, %s, %s, %s, %s, %s)"
        execute_query(self.config, query, (sheet_id, cell, json_key_id, cell_array, kotei_koumoku, array_index))