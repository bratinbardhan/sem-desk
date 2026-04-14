import os
import tempfile
import unittest
from app import create_app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(self.fd)
        self.client = create_app(self.db_path).test_client()

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_subject_attendance_and_undo(self):
        sub = self.client.post("/api/subjects", json={"code": "CS301", "name": "DSA", "credits": 4}).get_json()
        sid = sub["id"]
        after = self.client.post(f"/api/subjects/{sid}/attend", json={"present": False}).get_json()
        self.assertEqual(after["total_classes"], 1)
        self.assertEqual(after["attended"], 0)

        undone = self.client.post(f"/api/subjects/{sid}/undo").get_json()
        self.assertEqual(undone["total_classes"], 0)

    def test_cascade_delete_removes_units(self):
        sub = self.client.post("/api/subjects", json={"code": "CS302", "name": "COA", "credits": 3}).get_json()
        sid = sub["id"]
        self.client.post(f"/api/subjects/{sid}/units", json={"title": "Pipelining"})
        self.assertEqual(len(self.client.get(f"/api/subjects/{sid}/units").get_json()), 1)
        self.client.delete(f"/api/subjects/{sid}")
        self.assertEqual(len(self.client.get(f"/api/subjects/{sid}/units").get_json()), 0)


if __name__ == "__main__":
    unittest.main()
