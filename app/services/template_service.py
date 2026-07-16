from db.repositories.template_repository import TemplateRepository
from models.template import Template

class TemplateService:

    def __init__(self, config):
        self.config = config
        self.template_repo = TemplateRepository(config)
    
    def save_new_template(self, template: Template, sheets: list):
        return self.template_repo.save_template_with_sheets(template, sheets)
    
    def get_template_by_filename(self, filename: str):
        return self.template_repo.get_by_file_name(filename)