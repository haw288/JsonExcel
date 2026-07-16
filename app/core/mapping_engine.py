from models.mapping import Mapping

# json_key names that hold numeric amounts. Values under these keys are
# coerced to real int/float before being written to Excel so the cell's
# default alignment (right for numbers, left for text) is consistent,
# regardless of whether the source JSON sent a number or a numeric string.
AMOUNT_KEYS = {
    "F10TANKA",
    "dekikin",
    "dekizei",
    "seikin",
    "F10SURYO",
    "F10kingaku",
    "keiyakukingaku",
}

class MappingEngine:

    @staticmethod
    def _coerce_amount(value):
        if isinstance(value, list):
            return [MappingEngine._coerce_amount(v) for v in value]
        if isinstance(value, bool) or isinstance(value, (int, float)):
            return value
        if isinstance(value, str):
            cleaned = value.strip().replace(',', '')
            if not cleaned:
                return value
            try:
                if cleaned.lstrip('-').isdigit():
                    return int(cleaned)
                return float(cleaned)
            except ValueError:
                return value
        return value

    def build_instructions(self, mappings: list[Mapping], json_data: dict):
        instructions = []

        for m in mappings:
            # Handle fixed item (kotei_koumoku)
            if m.json_key_id is None and m.kotei_koumoku is not None:
                instructions.append({
                    "sheet": m.sheet_name,
                    "cell": m.cell,
                    "value": m.kotei_koumoku
                })
                continue

            key = m.json_key

            if m.array_source:
                container = json_data.get(m.array_source)

                # Array missing or empty → skip
                if not isinstance(container, list) or not container:
                    continue

                if m.array_index is not None:
                    # Pin ONE item -> this row's sheet/cell
                    if m.array_index >= len(container):
                        continue
                    item = container[m.array_index]
                    value = item.get(key) if isinstance(item, dict) else None
                else:
                    # Pull the field from EVERY item -> flatten into one list.
                    # Scalar per-item fields become a list of scalars (Case A);
                    # list per-item fields are concatenated in item order (Case B).
                    value = []
                    for item in container:
                        if not isinstance(item, dict):
                            continue
                        v = item.get(key)
                        if isinstance(v, list):
                            value.extend(v)
                        elif v is not None:
                            value.append(v)
            else:
                # Key not found → skip
                if key not in json_data:
                    continue

                value = json_data.get(key)

            # None → skip
            if value is None:
                continue

            # Empty list → skip
            if isinstance(value, list) and len(value) == 0:
                continue

            if key in AMOUNT_KEYS:
                value = self._coerce_amount(value)

            # Check if this is a predefined cell array mapping
            if m.cell_array and isinstance(value, list):
                # Parse comma-separated cells
                cells = [c.strip().upper() for c in m.cell_array.split(',') if c.strip()]
                
                # Map each array item to its predefined cell
                for i, item in enumerate(value):
                    if i < len(cells):  # Only map if we have a cell defined
                        instructions.append({
                            "sheet": m.sheet_name,
                            "cell": cells[i],
                            "value": item
                        })
            else:
                # Single cell or sequential array
                instructions.append({
                    "sheet": m.sheet_name,
                    "cell": m.cell,
                    "value": value
                })

        return instructions