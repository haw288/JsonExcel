from pathlib import Path
from models.template import Template

class TemplateLoader:

    def __init__(self, config):
        self.template_base = Path(config["paths"]["templates"])

    def get_template_path(self, template: Template):
        return self.template_base / template.file_name