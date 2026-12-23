import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from job_search import JobSearchError, infer_role, rank_jobs, search_jobs


class JobSearchTests(unittest.TestCase):
    def test_role(self):
        self.assertEqual(infer_role(["Python", "Machine Learning", "TensorFlow"]), "Machine Learning Engineer")
        self.assertEqual(infer_role(["Communication"]), "")

    def test_rank_and_deduplicate(self):
        rows = [
            {"job_id": "a", "job_title": "Developer", "job_description": "Python SQL Docker", "job_apply_link": "https://example.com/a"},
            {"job_id": "b", "job_title": "Developer", "job_description": "Python", "job_apply_link": "https://example.com/b"},
            {"job_id": "c", "job_title": "Developer", "job_description": "", "job_apply_link": "https://example.com/c"},
            {"job_id": "d", "job_title": "Developer", "job_description": "Python", "job_apply_link": "javascript:alert(1)"},
        ]
        jobs = rank_jobs(rows + [rows[0]], ["Python", "SQL"])
        self.assertEqual([j["score"] for j in jobs], [100, 67, None])
        self.assertEqual(jobs[1]["missing"], ["Docker"])

    @patch.dict(os.environ, {"JSEARCH_API_KEY": ""})
    def test_missing_key(self):
        with self.assertRaisesRegex(JobSearchError, "not configured"):
            search_jobs(["Python"], "", "India")

    @patch.dict(os.environ, {"JSEARCH_API_KEY": "dummy-not-a-real-key"})
    @patch("job_search.urlopen")
    def test_provider(self, open_mock):
        data = {"status": "OK", "data": [{"jobs": [{"job_id": "a", "job_title": "Python Developer", "job_apply_link": "https://example.com/apply"}]}]}
        open_mock.return_value = io.BytesIO(json.dumps(data).encode())
        query, results = search_jobs(["Python"], "", "Chennai", "INTERN", True)
        req = open_mock.call_args.args[0]
        params = parse_qs(urlsplit(req.full_url).query)
        self.assertEqual(params["country"], ["in"])
        self.assertEqual(params["employment_types"], ["INTERN"])
        self.assertEqual(params["work_from_home"], ["true"])
        self.assertEqual(results[0]["score"], 100)
        self.assertEqual(query, "Software Developer jobs in Chennai")

    @patch.dict(os.environ, {"JSEARCH_API_KEY": "dummy-not-a-real-key"})
    @patch("job_search.urlopen")
    def test_quota(self, open_mock):
        open_mock.side_effect = HTTPError("https://example.com", 429, "", {}, None)
        with self.assertRaisesRegex(JobSearchError, "quota"):
            search_jobs(["Python"], "", "India")

    @patch.dict(os.environ, {"JSEARCH_API_KEY": "dummy-not-a-real-key"})
    @patch("job_search.urlopen")
    def test_empty(self, open_mock):
        open_mock.return_value = io.BytesIO(b'{"status":"OK","data":[]}')
        self.assertEqual(search_jobs(["Python"], "", "India")[1], [])


if __name__ == "__main__":
    unittest.main()
