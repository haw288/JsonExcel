import requests
from pathlib import Path
from datetime import datetime

from db.repositories.template_repository import TemplateRepository
from db.repositories.mapping_repository import MappingRepository
from services.sekousha_service import SekoushaService

from core.mapping_engine import MappingEngine
from core.excel_writer import ExcelWriter
from core.template_loader import TemplateLoader

class ExportService:

    def __init__(self, config):
        self.config = config
        self.template_repo = TemplateRepository(config)
        self.mapping_repo = MappingRepository(config)

        self.mapping_engine = MappingEngine()
        self.template_loader = TemplateLoader(config)
        self.sekousha_service = SekoushaService(config)

    def get_shimebi_folder(self, shimebi: int) -> str:
        if shimebi == 99:
            return "末日"
        return f"{shimebi}日"

    def build_sekousha_name_map(self):
        try:
            sekoushas = self.sekousha_service.get_all_sekoushas()
            return {str(item.get("id")): item.get("name", "") for item in sekoushas}
        except Exception:
            return {}

    def format_missing_template_message(self, key, soukatsu_flag, sekousha_name_map):
        if soukatsu_flag:
            sekousha_id = str(key)
            sekousha_name = sekousha_name_map.get(sekousha_id, "名称不明")
            return (
                f"{sekousha_id}: {sekousha_name}, "
                "\n総括書のテンプレートが見つかりませんでした。"
            )

        parts = str(key).split("_")
        sekousha_id = parts[0]
        keiyaku_flag = parts[1] if len(parts) > 1 else "0"
        sekousha_name = sekousha_name_map.get(sekousha_id, "名称不明")
        keiyaku_label = "契約" if keiyaku_flag == "1" else "契約外"
        return (
            f"{sekousha_id}: {sekousha_name} ({keiyaku_label})"
            "\n請求書のテンプレートが見つかりませんでした。"
        )

    def run(self, selected_categories=None, seikyuu_ym=None, sougou_flag=False, kouji_code=None, soukatsu_flag=False, sekousha_code=None):
        # Fetch Data
            
        if soukatsu_flag:
            api_url = self.config.get("api", {}).get("soukatsu_url")
            if not api_url:
                raise Exception("設定ファイル（app_config.json）に 'soukatsu_url' が定義されていません。")
            params = {}
            if seikyuu_ym:
                params["seikyuuYM"] = seikyuu_ym
            if sekousha_code:
                params["SekoushaCode"] = sekousha_code
        else:
            api_url = self.config.get("api", {}).get("seikyuusho_url")
            if not api_url:
                raise Exception("設定ファイル（app_config.json）に 'seikyuusho_url' が定義されていません。")
            params = {}
            if seikyuu_ym:
                params["seikyuuYM"] = seikyuu_ym
            if sougou_flag:
                params["sougouFlag"] = 1
            if kouji_code:
                params["koujiCode"] = kouji_code

        try:
            response = requests.get(
                api_url,
                params=params,
                timeout=30
            )
            print(response.url)
            response.raise_for_status()
            api_data = response.json()
        except Exception as e:
            raise Exception(f"APIからのデータ取得に失敗しました。\n{e}")
            
        if not api_data:
            raise Exception("APIからのデータが空です。")

        # Create output folder
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = Path(self.config["paths"]["output"]) / timestamp
        output_dir.mkdir(parents=True, exist_ok=True)

        writer = ExcelWriter(
            template_path=self.config["paths"]["templates"],
            output_path=output_dir
        )

        missing_templates = []
        created_dirs = {}
        sekousha_name_map = self.build_sekousha_name_map()

        for key, data in api_data.items():
            shimebi = data.get("shimebi")

            if selected_categories and shimebi not in selected_categories:
                continue

            if soukatsu_flag:
                sekousha_id = key # Assuming key is sekousha_id (eg. "23")
                templates = self.template_repo.get_by_sekousha_id_and_type(sekousha_id, "総括書")
            else:
                parts = str(key).split("_") # Assuming key format is "sekoushaId_keiyakuFlag" (eg. "23_0" or "23_1")
                sekousha_id = parts[0]
                keiyaku_flag = parts[1] if len(parts) > 1 else "0"
                templates = self.template_repo.get_by_sekousha_id_and_keiyaku(sekousha_id, keiyaku_flag, "請求書")

            if not templates:
                missing_templates.append(
                    self.format_missing_template_message(key, soukatsu_flag, sekousha_name_map)
                )
                continue

            for template in templates:
                mappings = self.mapping_repo.get_by_template(template.id)

                instructions = self.mapping_engine.build_instructions(
                    mappings,
                    data
                )

                template_file = self.template_loader.get_template_path(template)

                # Shimebi-based folder
                category_folder_name = self.get_shimebi_folder(shimebi)

                if category_folder_name not in created_dirs:
                    category_dir = output_dir / category_folder_name
                    category_dir.mkdir(parents=True, exist_ok=True)
                    created_dirs[category_folder_name] = category_dir

                category_dir = created_dirs[category_folder_name]
                
                # --- Extract koujimei and format the new file name ---
                koujimei = data.get("koujimei", "").strip()
                
                # Break down original filename into its name stem and extension
                original_path = Path(template.file_name)
                
                if koujimei:
                    # Result: originalName_koujimei.xlsx
                    new_file_name = f"{original_path.stem}_{koujimei}{original_path.suffix}"
                else:
                    # Fallback to just original file name if koujimei is empty/missing
                    new_file_name = template.file_name

                output_file = category_dir / new_file_name
                # output_file = category_dir / template.file_name

                writer.write(
                    template_file=str(template_file),
                    instructions=instructions,
                    output_file=str(output_file)
                )

        # --- Call Second Endpoint ---
        api_error = None
        if not soukatsu_flag:
            update_url = self.config.get("api", {}).get("update_url")
            if update_url:
                try:
                    # Use the same params as the first call
                    resp = requests.get(update_url, params=params, timeout=30)
                    resp.raise_for_status()
                    print(f"[INFO] Successfully called update endpoint: {update_url}")
                except Exception as e:
                    api_error = str(e)
            else:
                raise Exception("設定ファイル（app_config.json）に 'update_url' が定義されていません。")

        return missing_templates, api_error