from pathlib import Path
import re
import xml.etree.ElementTree as ET
import subprocess
import shutil
import datetime
import json
import time
import math
from collections import defaultdict

# Repository and project paths
REPO_ROOT = Path(__file__).parent.parent
PROJECT_ROOT = REPO_ROOT / "codebase"
SRC_MAIN = PROJECT_ROOT / "src" / "main" / "java"
SRC_TEST = PROJECT_ROOT / "src" / "test" / "java"
REPORTS_DIR = REPO_ROOT / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

ETREE = ET
RE = re
SUBPROCESS = subprocess
SHUTIL = shutil
DATETIME = datetime
JSON = json
TIME = time
MATH = math
DEFAULTDICT = defaultdict
