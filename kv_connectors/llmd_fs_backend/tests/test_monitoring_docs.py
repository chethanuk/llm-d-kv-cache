import unittest
from pathlib import Path

class TestMonitoringDocs(unittest.TestCase):
    def test_no_user_monitoring_stack_in_docs(self):
        repo_root = Path(__file__).resolve().parent.parent.parent.parent

        # 1. Verify monitoring manifests directory is deleted
        mon_dir = repo_root / "kv_connectors" / "llmd_fs_backend" / "docs" / "deployment" / "monitoring"
        self.assertFalse(mon_dir.exists(), f"expected {mon_dir} to be deleted, but it still exists")

        # 2. Verify monitoring.md content
        mon_md_path = repo_root / "kv_connectors" / "llmd_fs_backend" / "docs" / "monitoring.md"
        mon_md = mon_md_path.read_text()

        self.assertNotIn("kubectl apply -f docs/deployment/monitoring", mon_md, "monitoring.md still references kubectl apply for local monitoring manifests")
        self.assertIn("llm-d/llm-d", mon_md, "monitoring.md is missing reference to llm-d/llm-d")
        self.assertIn("docs/operations/observability", mon_md, "monitoring.md is missing reference to llm-d observability docs")
        self.assertIn("vllm:kv_offload_total_bytes", mon_md, "monitoring.md is missing metric catalog entries")

        # 3. Verify README.md content
        readme_path = repo_root / "kv_connectors" / "llmd_fs_backend" / "README.md"
        readme = readme_path.read_text()

        self.assertNotIn("complete monitoring setup (Prometheus, Grafana", readme, "README.md still advertises local complete monitoring setup")
        self.assertIn("llm-d/llm-d docs/operations/observability", readme, "README.md is missing link/reference to llm-d observability docs")

if __name__ == "__main__":
    unittest.main()
