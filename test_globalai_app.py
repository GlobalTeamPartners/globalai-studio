# -*- coding: utf-8 -*-
import base64
import io
import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

import app as gapp


class TestGlobalAIApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tp = Path(self.tmp.name)
        gapp.DATA_DIR = tp
        gapp.MEDIA_DIR = tp / "media"
        gapp.DOCS_DIR = tp / "docs"
        gapp.DB_PATH = tp / "test_globalai.db"
        gapp.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
        gapp.DOCS_DIR.mkdir(parents=True, exist_ok=True)
        gapp._init_db()
        self.client = TestClient(gapp.app)

    def tearDown(self):
        self.tmp.cleanup()

    def test_health_and_html_and_sales_plan(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])

        rh = self.client.get("/")
        self.assertEqual(rh.status_code, 200)
        self.assertIn("GlobalAI Studio", rh.text)
        self.assertNotIn("Syntex AI Studio", rh.text)

        rs = self.client.get("/api/sales-plan")
        self.assertEqual(rs.status_code, 200)
        sp = rs.json()
        self.assertGreaterEqual(len(sp["competitors"]), 5)
        self.assertGreaterEqual(len(sp["tiers"]), 4)
        self.assertIn("google_programs_truth", sp)

    def test_google_email_referral_byok_and_pipelines(self):
        # 1. Referrer registers with Gmail
        r1 = self.client.post("/api/auth/register", json={"email": "vlaslav.owner@gmail.com", "name": "Vlaslav"})
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertTrue(d1["ok"])
        ref_code = d1["user"]["ref_code"]
        self.assertTrue(ref_code.startswith("GLB-"))
        self.assertEqual(d1["user"]["credits_balance"], 100)

        # 2. Invited user (Alberta) registers via referral link -> gets +150 bonus credits!
        r2 = self.client.post("/api/auth/register", json={
            "email": "aliashirani.test@gmail.com",
            "name": "Alberta",
            "referral_code": ref_code,
        })
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()
        self.assertEqual(d2["user"]["credits_balance"], 150)
        tok2 = d2["token"]

        # 3. Music generation charges credits (3 cr) AND releases +30 referral tokens to Referrer!
        rg = self.client.post(
            "/api/globalai/generate",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"studio": "audio", "model_id": "globalai-music-suno", "prompt": "cinematic lofi 92 bpm"},
        )
        self.assertEqual(rg.status_code, 200)
        gd = rg.json()
        self.assertTrue(gd["ok"])
        self.assertEqual(gd["credits_charged"], 3)
        self.assertEqual(gd["referrer_bonus_released"], 30)
        self.assertEqual(gd["user"]["credits_balance"], 147)

        # Verify generated WAV downloads cleanly via /api/globalai/file/...
        rf = self.client.get(gd["file_url"])
        self.assertEqual(rf.status_code, 200)
        self.assertEqual(rf.content[:4], b"RIFF")
        with wave.open(io.BytesIO(rf.content), "rb") as wf:
            self.assertGreater(wf.getnframes(), 50000)

        # Referrer balance is now 100 + 30 = 130
        rm1 = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {d1['token']}"})
        self.assertEqual(rm1.json()["user"]["credits_balance"], 130)
        self.assertEqual(rm1.json()["user"]["credits_earned_ref"], 30)

        # 4. BYOK mode: once user attaches their personal Google AI Studio key, credits_charged == 0!
        rbyok = self.client.post(
            "/api/auth/byok",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"byok_gemini_key": "AIzaSyFakeTestByokKey1234567890"},
        )
        self.assertEqual(rbyok.status_code, 200)
        self.assertTrue(rbyok.json()["user"]["has_byok_key"])

        buf = io.BytesIO()
        Image.new("RGB", (200, 200), (80, 140, 200)).save(buf, format="JPEG")
        b64_up = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        rup = self.client.post(
            "/api/globalai/generate",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"studio": "images", "model_id": "upscale-4x-hd", "prompt": "4x upscale", "image_base64": b64_up},
        )
        self.assertEqual(rup.status_code, 200)
        ud = rup.json()
        self.assertTrue(ud["byok_used"])
        self.assertEqual(ud["credits_charged"], 0)
        self.assertEqual(ud["user"]["credits_balance"], 147)

        # 5. Multi-step Reels Pipeline & PDF export work cleanly
        rp = self.client.post(
            "/api/globalai/pipeline",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"pipeline_id": "reels_factory", "topic": "Alberta Beauty Club"},
        )
        self.assertEqual(rp.status_code, 200)
        self.assertTrue(rp.json()["ok"])
        self.assertTrue(rp.json()["image_url"])
        self.assertTrue(rp.json()["audio_url"])

        rpdf = self.client.post(
            "/api/globalai/generate",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"studio": "docs", "model_id": "globalai-pdf", "prompt": "GlobalAI Partnership Plan"},
        )
        self.assertEqual(rpdf.status_code, 200)
        self.assertTrue(rpdf.json()["file_url"].endswith(".pdf"))
        fpdf = self.client.get(rpdf.json()["file_url"])
        self.assertEqual(fpdf.content[:4], b"%PDF")


if __name__ == "__main__":
    unittest.main(verbosity=2)
