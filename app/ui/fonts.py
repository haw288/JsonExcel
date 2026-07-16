import tkinter.font as tkfont

# Centralized named fonts for the application. These are initialized lazily
# by calling init_fonts() after the Tk root/window exists.
FONT_FAMILY = "Yu Gothic"

# Font objects (populated by init_fonts)
TITLE = None
HEADER = None
FORM_LABEL = None
FORM_LABEL_BOLD = None
TABLE_HEADER = None
LABEL_ITALIC = None
LISTBOX = None


def init_fonts(family: str = None):

    global FONT_FAMILY, TITLE, HEADER, FORM_LABEL, FORM_LABEL_BOLD, TABLE_HEADER, LABEL_ITALIC, LISTBOX

    if family:
        FONT_FAMILY = family

    # Avoid re-initializing
    if TITLE is not None:
        return

    TITLE = tkfont.Font(family=FONT_FAMILY, size=18, weight="bold")
    HEADER = tkfont.Font(family=FONT_FAMILY, size=14, weight="bold")
    FORM_LABEL = tkfont.Font(family=FONT_FAMILY, size=10)
    FORM_LABEL_BOLD = tkfont.Font(family=FONT_FAMILY, size=10, weight="bold")
    TABLE_HEADER = tkfont.Font(family=FONT_FAMILY, size=10, weight="bold")
    LABEL_ITALIC = tkfont.Font(family=FONT_FAMILY, size=9, slant="italic")
    LISTBOX = tkfont.Font(family=FONT_FAMILY, size=10)
