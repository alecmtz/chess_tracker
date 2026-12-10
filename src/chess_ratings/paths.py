from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
SECRETS_DIR = PROJECT_ROOT / "secrets"
REPORT_DIR = DATA_DIR / "reports"
RAW_DIR = DATA_DIR / "raw"
BACKUP_DIR = DATA_DIR / "backups"
