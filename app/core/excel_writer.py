import warnings
from openpyxl import load_workbook
from openpyxl.utils import range_boundaries
from core.drawing_preserver import graft_drawings

warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')

class ExcelWriter:

    def __init__(self, template_path: str, output_path: str):
        self.template_path = template_path
        self.output_path = output_path

    def write(self, template_file: str, instructions: list, output_file: str):
        
        is_xlsm = template_file.lower().endswith('.xlsm')
        
        wb = load_workbook(template_file, keep_vba=is_xlsm)

        # --------------------------------------------------------------------------
        # Global sheet cache to prevent looping merged_cells repeatedly
        # Structure: { "SheetName": { column_index: { row_number: (min_row, max_row) } } }
        # --------------------------------------------------------------------------
        sheet_merged_maps = {}

        for ins in instructions:
            sheet_name = ins["sheet"]
            cell = ins["cell"]
            value = ins["value"]

            try:
                sheet = wb[sheet_name]
            except KeyError:
                from pathlib import Path
                filename = Path(template_file).name
                raise Exception(f"{filename} ファイルにシート「{sheet_name}」が存在しません。")

            # Build the map for this sheet ONCE if it hasn't been built yet
            if sheet_name not in sheet_merged_maps:
                sheet_merged_maps[sheet_name] = {}
                
                # This loop now runs EXACTLY ONCE per sheet per file!
                for r in sheet.merged_cells.ranges:
                    min_col, min_row, max_col, max_row = range_boundaries(r.coord)
                    
                    # Map every column and row inside this merged range
                    for col_idx in range(min_col, max_col + 1):
                        if col_idx not in sheet_merged_maps[sheet_name]:
                            sheet_merged_maps[sheet_name][col_idx] = {}
                        
                        for row_idx in range(min_row, max_row + 1):
                            sheet_merged_maps[sheet_name][col_idx][row_idx] = (min_row, max_row)

            # Handle list (vertical write)
            if isinstance(value, list):
                col_letter = ''.join(filter(str.isalpha, cell))
                start_row = int(''.join(filter(str.isdigit, cell)))
                target_col_idx = sheet[f"{col_letter}1"].column 

                # Fetch the pre-built map for this specific column
                # Returns an empty dict if the column has no merged cells at all
                column_merged_map = sheet_merged_maps[sheet_name].get(target_col_idx, {})

                current_row = start_row
                for v in value:
                    # O(1) dictionary lookup
                    if current_row in column_merged_map:
                        top_left_row, max_row = column_merged_map[current_row]
                        sheet[f"{col_letter}{top_left_row}"] = v
                        current_row = max_row + 1
                    else:
                        sheet[f"{col_letter}{current_row}"] = v
                        current_row += 1

            else:
                sheet[cell] = value

        wb.save(output_file)

        # openpyxl silently drops drawing shapes/text-boxes on save (though not
        # plain embedded pictures) -- copy them back in from the template.
        graft_drawings(template_file, output_file)