"""Offline regression tests for missed recordings, ready Shorts and custom images."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from PIL import Image
import uploader as u


class WatchRecoveryTests(unittest.TestCase):
    def test_baseline_growth_and_recovery_across_restarts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            captures = root / "captures"
            captures.mkdir()
            old = captures / "old.mp4"
            old.write_bytes(b"old")
            with (patch.object(u, "WATCH_FOLDER", str(captures)),
                  patch.object(u, "WATCH_REVIEWED_FILE", str(root / "reviewed.json")),
                  patch.object(u, "UPLOAD_JOURNAL_FILE", str(root / "journal.json"))):
                first = u.RecordingHandler(None, [])
                first.scan_missed_recordings()
                self.assertTrue(first.pending.empty())
                event = SimpleNamespace(is_directory=False, src_path=str(old))
                first.on_modified(event)
                self.assertTrue(first.pending.empty())
                with old.open("ab") as stream:
                    stream.write(b"x" * (1024 * 1024 + 3))
                first.on_modified(event)
                self.assertEqual(first.pending.get_nowait(), str(old))
                first.completed_path(str(old))
                first.remember_reviewed(str(old))
                missed = captures / "missed.mp4"
                missed.write_bytes(b"new")
                second = u.RecordingHandler(None, [])
                second.scan_missed_recordings()
                second.scan_missed_recordings()
                self.assertEqual(second.pending.qsize(), 1)
                self.assertEqual(second.pending.get_nowait(), str(missed))
                second.completed_path(str(missed))
                second.remember_reviewed(str(missed))
                third = u.RecordingHandler(None, [])
                third.scan_missed_recordings()
                self.assertTrue(third.pending.empty())


class ReadyShortTests(unittest.TestCase):
    def test_validation_does_not_convert(self):
        with (patch.object(u, "_short_tools", return_value=("ffmpeg", "ffprobe")),
              patch.object(u, "_probe_video", return_value=(180, 1080, 1920)) as probe,
              patch.object(u, "make_vertical_short") as convert):
            u.validate_ready_short("edited.mp4")
            probe.assert_called_once_with("edited.mp4", "ffprobe")
            convert.assert_not_called()
            for metadata in [(181, 1080, 1920), (60, 1920, 1080)]:
                probe.return_value = metadata
                with self.assertRaises(ValueError):
                    u.validate_ready_short("edited.mp4")

    def test_custom_thumbnail_keeps_source(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.png"
            Image.new("RGB", (108, 192), "blue").save(source)
            with patch.object(u, "BASE_DIR", folder):
                copy = Path(u.copy_custom_thumbnail(str(source)))
                self.assertEqual(copy.suffix, ".png")
                self.assertEqual(copy.read_bytes(), source.read_bytes())
                self.assertNotEqual(copy, source)
                u.delete_after_thumbnail_success({"thumbnail_path": str(copy)})
                self.assertTrue(source.exists())
                self.assertFalse(copy.exists())

    def test_short_thumbnail_is_deferred_until_processing_finishes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            image = root / "job.png"
            video = root / "edited.mp4"
            image.write_bytes(b"image")
            video.write_bytes(b"video")
            with (patch.object(u, "PENDING_THUMBNAILS_FILE", str(root / "pending.json")),
                  patch.object(u, "get_short_status_youtube", return_value=MagicMock()),
                  patch.object(u, "short_processing_complete", return_value=False) as status,
                  patch.object(u, "upload_thumbnail") as upload):
                u.save_pending_thumbnails({"id": {"thumbnail_path": str(image),
                                                 "video_path": str(video), "is_short": True}})
                u.retry_pending_thumbnails(MagicMock())
                upload.assert_not_called()
                self.assertTrue(video.exists())
                status.return_value = True
                api = MagicMock()
                u.retry_pending_thumbnails(api)
                upload.assert_called_once_with(api, "id", str(image))
                self.assertEqual(u.load_pending_thumbnails(), {})
                self.assertFalse(video.exists())


if __name__ == "__main__":
    unittest.main()
