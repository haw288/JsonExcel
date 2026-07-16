import requests

class KoujiService:
    def __init__(self, config):
        self.config = config
        self.koujis = {}

    def get_kouji_name(self, kouji_id):
        if not kouji_id:
            return None
        
        api_url = self.config.get("api", {}).get("kouji_url")
        if not api_url:
            raise Exception("設定ファイル（app_config.json）に 'kouji_url' が定義されていません。")
        
        try:
            response = requests.get(
                api_url,
                params={"koujiId": kouji_id},
                timeout=30)
            response.raise_for_status()
            data: dict = response.json()
        except Exception as e:
            raise Exception(f"APIからの工事データ取得に失敗しました。\n{e}")
            
        # Assuming data is in the format: {"1": {"koujiId": 1, "koujiName": "Name"}}
        kouji = data
        return kouji.get(kouji_id, {}).get("koujiName")