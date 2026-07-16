import requests

class SekoushaService:
    def __init__(self, config):
        self.config = config

    def get_all_sekoushas(self):        
        api_url = self.config.get("api", {}).get("sekousha_url")
        if not api_url:
            raise Exception("設定ファイル（app_config.json）に 'sekousha_url' が定義されていません。")
        
        try:
            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            raise Exception(f"APIからの施工者リスト取得に失敗しました。\n{e}")
            
        # Assuming data is in the format: {"1": {"sekousha_id": 1, "sekousha_name": "Name"}, ...}
        sekoushas = []
        for key, val in data.items():
            sekoushas.append({
                "id": val.get("sekousha_id"),
                "name": val.get("sekousha_name", "")
            })
        return sekoushas