from checker.manifest import with_version
from checker.version import Version

MANIFEST = """{
  "name": "craft",
  "version": "0.7.0",
  "description": "Entwürfe – first",
  "keywords": [
    "workflow"
  ]
}
"""


def test_new_version_changes_nothing_else_in_the_manifest():
    assert with_version(MANIFEST, Version(0, 7, 1)) == MANIFEST.replace("0.7.0", "0.7.1")
