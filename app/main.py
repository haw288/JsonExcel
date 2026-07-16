from pathlib import Path
import json
from ui.app_container import MainApp
from core.path_utils import resolve_app_path

def main():
    config = load_config()

    app = MainApp(config)
    app.mainloop()

def load_config():
    config_path = resolve_app_path("config/app_config.json")

    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)
    
    # Resolve all relative paths inside the config dictionary relative to the app base directory
    if "paths" in config:
        for key, val in config["paths"].items():
            if val:
                config["paths"][key] = str(resolve_app_path(val))
                
    return config

if __name__ == "__main__":
    main()