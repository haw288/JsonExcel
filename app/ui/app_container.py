import ttkbootstrap as ttk
import tkinter.font as tkfont
from ttkbootstrap.constants import *
from ui.dashboard import DashboardScreen
from ui.mapping_screen import MappingScreen
from ui.template_add import TemplateAddScreen
from ui.template_manage import ManageTemplatesScreen
from ui import fonts
from services.export_service import ExportService
from services.mapping_service import MappingService
from services.kouji_service import KoujiService
from services.sekousha_service import SekoushaService
from services.template_service import TemplateService

class MainApp(ttk.Window):
    def __init__(self, config):
        super().__init__(
            title=config["app"]["title"],
            themename=config["app"]["theme"],
            resizable=(True, True)
        )
        
        style = ttk.Style()
        style.theme.colors.info="#39b3d7"

        # Set global default font family for Tk and ttk widgets
        FONT_FAMILY = "Yu Gothic"
        try:
            default_font = tkfont.nametofont("TkDefaultFont")
            default_font.configure(family=FONT_FAMILY)
        except Exception:
            pass

        # Apply to ttk styles
        style.configure('.', font=(FONT_FAMILY, 10))
        style.configure('TLabel', font=(FONT_FAMILY, 10))
        style.configure('TButton', font=(FONT_FAMILY, 10))
        style.configure('TCheckbutton', font=(FONT_FAMILY, 10))

        # Initialize named tk fonts now that the Tk root exists
        try:
            fonts.init_fonts(FONT_FAMILY)
        except Exception:
            pass

        # Initialize services ONCE
        self.export_service = ExportService(config)
        self.mapping_service = MappingService(config)
        self.kouji_service = KoujiService(config)
        self.template_service = TemplateService(config)
        self.sekousha_service = SekoushaService(config)
        self.config = config
        
        self.container = ttk.Frame(self)
        self.container.pack(fill=BOTH, expand=YES)
        
        self.frames = {}
        self.show_dashboard()

    def show_dashboard(self):
        if "mapping" in self.frames:
            self.frames["mapping"].destroy()
            del self.frames["mapping"]
            
        self.frames["dashboard"] = DashboardScreen(
            self.container,
            self.export_service,
            self.kouji_service,
            self.sekousha_service,
            on_manage_mappings=self.show_mapping
        )
        self.frames["dashboard"].pack(fill=BOTH, expand=YES)

    def show_mapping(self):
        if "dashboard" in self.frames:
            self.frames["dashboard"].destroy()
            del self.frames["dashboard"]

        if "template_add" in self.frames:
            self.frames["template_add"].destroy()
            del self.frames["template_add"]
            
        self.frames["mapping"] = MappingScreen(
            self.container, 
            self.mapping_service,
            self.sekousha_service,
            on_back=self.show_dashboard,
            on_template_add=self.show_template_add
        )
        self.frames["mapping"].pack(fill=BOTH, expand=YES)

    def show_template_add(self):
        if "mapping" in self.frames:
            self.frames["mapping"].destroy()
            del self.frames["mapping"]

        if "manage_templates" in self.frames:
            self.frames["manage_templates"].destroy()
            del self.frames["manage_templates"]

        self.frames["template_add"] = TemplateAddScreen(
            self.container,
            self.template_service,
            self.sekousha_service,
            on_back=self.show_mapping,
            on_manage_templates=self.show_manage_templates,
        )
        self.frames["template_add"].pack(fill=BOTH, expand=YES)

    def show_manage_templates(self):
        if "template_add" in self.frames:
            self.frames["template_add"].destroy()
            del self.frames["template_add"]

        self.frames["manage_templates"] = ManageTemplatesScreen(
            self.container,
            self.template_service,
            self.sekousha_service,
            on_back=self.show_template_add,
        )
        self.frames["manage_templates"].pack(fill=BOTH, expand=YES)

