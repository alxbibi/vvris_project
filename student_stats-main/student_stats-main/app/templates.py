from pathlib import Path

from starlette.templating import Jinja2Templates

TEMPALATE_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPALATE_DIR)
