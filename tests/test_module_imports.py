import os
import subprocess
import sys
import unittest
from pathlib import Path


class ModuleImportTests(unittest.TestCase):
    def test_operator_role_does_not_shadow_stdlib_operator(self):
        package_directory = Path(__file__).resolve().parents[1] / "parkquito"
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import enum, operator; print(operator.__file__)",
            ],
            cwd=package_directory,
            capture_output=True,
            check=False,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        operator_path = Path(result.stdout.strip()).resolve()
        self.assertNotEqual(operator_path.parent, package_directory.resolve())


if __name__ == "__main__":
    unittest.main()
