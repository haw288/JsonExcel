from db.repositories.template_repository import TemplateRepository
from db.repositories.mapping_repository import MappingRepository
from db.db_utils import transaction

class MappingService:
    def __init__(self, config):
        self.config = config
        self.template_repo = TemplateRepository(config)
        self.mapping_repo = MappingRepository(config)

    def get_templates_by_sekousha(self, sekousha_id):
        templates = self.template_repo.get_by_sekousha_id(sekousha_id)
        return [{'id': t.id, 'name': t.file_name, 'type': t.type} for t in templates]

    def get_sheets_for_template(self, template_id):
        return self.template_repo.get_sheets_by_template(template_id)

    def get_mappings_for_template(self, template_id):
        mappings = self.mapping_repo.get_by_template(template_id)
        # MappingScreen uses dict(m), so we convert objects to dictionaries
        return [{
            'id': m.id,
            'sheet_id': m.sheet_id,
            'cell': m.cell,
            'cell_array': m.cell_array,
            'json_key_id': m.json_key_id,
            'json_key': m.json_key,
            'description': m.description,
            'template_id': template_id,
            'kotei_koumoku': m.kotei_koumoku,
            'is_kotei': m.json_key_id is None and m.kotei_koumoku is not None,
            'array_index': m.array_index,
            'array_source': m.array_source
        } for m in mappings]

    def get_json_keys(self):
        return self.mapping_repo.get_all_json_keys()

    def save_mappings(self, template_id, mappings_list):
        # Validation: Check for duplicates
        sheets = self.template_repo.get_sheets_by_template(template_id)
        sheet_dict = {s['id']: s['sheet_name'] for s in sheets}

        # array_index only makes sense for json_keys that live inside an array (array_source set)
        json_key_by_id = {jk['id']: jk for jk in self.mapping_repo.get_all_json_keys()}
        for m in mappings_list:
            if m.get('array_index') is not None:
                jk = json_key_by_id.get(m.get('json_key_id'))
                if not jk or not jk.get('array_source'):
                    raise Exception("「配列(何番目)」は配列項目にのみ指定できます。")
        
        # Map (sheet_id, specific_cell) -> index of the row that claimed it
        seen_cells = {} 
        
        for current_idx, m in enumerate(mappings_list):
            sheet_id = m.get('sheet_id')
            
            # Gather all unique cells occupied by THIS specific row
            occupied_cells = set()
            
            cell = m.get('cell', '').replace(" ", "").upper()
            if cell:
                occupied_cells.add(cell)
                
            cell_array_raw = m.get('cell_array')
            if cell_array_raw:
                array_cells = [c.replace(" ", "").upper() for c in cell_array_raw.split(',') if c.strip()]
                occupied_cells.update(array_cells)

            if not sheet_id or not occupied_cells:
                raise Exception("すべてのマッピングでシートとセルを指定してください。")
                
            # Check each cell against other rows
            for specific_cell in occupied_cells:
                key = (sheet_id, specific_cell)
                
                # If the cell was seen before, check who claimed it
                if key in seen_cells:
                    previous_idx = seen_cells[key]
                    # If a DIFFERENT row already claimed it, we have a true duplicate!
                    if previous_idx != current_idx:
                        sheet_name = sheet_dict.get(sheet_id, "Unknown Sheet")
                        raise Exception(
                            f"シート「{sheet_name}」のセル「{specific_cell}」に重複したマッピングがあります。"
                        )
                
                # Register that this row owns this cell
                seen_cells[key] = current_idx

        # Business Logic: Delete old before inserting new
        with transaction(self.config):
            self.mapping_repo.delete_by_template(template_id)
            
            for m in mappings_list:
                self.mapping_repo.insert_mapping(
                    sheet_id=m['sheet_id'],
                    cell=m['cell'].replace(" ", "").upper(),
                    json_key_id=m.get('json_key_id'),
                    cell_array=m['cell_array'].replace(" ", "").upper() if m.get('cell_array') else None,
                    kotei_koumoku=m.get('kotei_koumoku'),
                    array_index=m.get('array_index')
                )