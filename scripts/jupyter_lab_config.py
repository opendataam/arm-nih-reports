from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
c = get_config()  # noqa: F821
c.ServerApp.root_dir = str(ROOT)
c.ServerApp.open_browser = True
c.ServerApp.port_retries = 50
c.ServerApp.disable_check_xsrf = False
