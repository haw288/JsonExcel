# 請求データエクセル出力アプリ

## Setup Instructions

# 1. Create virtual environment

```bash
python -m venv venv
```

# 2. Activate it
## Windows:

```bash
venv\Scripts\activate
```
## Mac/Linux::
```bash
source venv/bin/activate
```

# 3. Install dependencies
```bash
pip install -r requirements.txt
```

# 4. Run the app
```bash
python app/main.py
```

---
## To test with local JSON data
```bash
#config/app_config.json:
"paths": {
    "templates": "templates", # Templates folder path
    "output": "output", # Output folder path
    "data_file": "data/data.json" # or Absolute path: "C:\\desktop\\data.json"
},
"api": {
    "use_api": false, # set to false to use local JSON data
    "url": "http://localhost:8080/../..",
    "update_url": "http://localhost:8080/../..",
    "sekousha_url": "http://localhost:8080/../.."
}
````
## To test with API data
```bash
#config/app_config.json:
"paths": {
    "templates": "templates", # Templates folder path
    "output": "output", # Output folder path
    "data_file": "data/data.json" # or Absolute path: "C:\\desktop\\data.json"
},
"api": {
    "use_api": true, # set to true
    "url": "http://localhost:8080/../..",
    "update_url": "http://localhost:8080/../..",
    "sekousha_url": "http://localhost:8080/../.."
}
````
