"""Metadados compartilhados pelo catálogo funcional e pelo relatório HTML."""
from __future__ import annotations

import json
from pathlib import Path


CATALOG_PATH = Path(__file__).with_name("functional_test_catalog.json")
TEST_METADATA = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
