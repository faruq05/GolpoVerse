import wave

import numpy as np

from app.jobs.cache import clear_cache, forget_job, reset_cache, save_line


def test_saved_lines_are_removed_when_cleared(tmp_path):
    folder = tmp_path / "cache"
    reset_cache(folder)
    save_line(folder, "job1", 0, np.zeros(480, dtype=np.float32), 24_000)
    with wave.open(str(folder / "job1" / "0000.wav")) as handle:
        assert handle.getframerate() == 24_000
        assert handle.getnframes() == 480
    clear_cache(folder)
    assert not folder.exists()


def test_forgetting_a_job_removes_only_its_audio(tmp_path):
    folder = tmp_path / "cache"
    reset_cache(folder)
    save_line(folder, "job1", 0, np.zeros(10, dtype=np.float32), 24_000)
    save_line(folder, "job2", 0, np.zeros(10, dtype=np.float32), 24_000)
    forget_job(folder, "job1")
    assert not (folder / "job1").exists()
    assert (folder / "job2" / "0000.wav").exists()


def test_reset_empties_a_folder_left_by_a_killed_run(tmp_path):
    folder = tmp_path / "cache"
    save_line(folder, "old", 0, np.zeros(10, dtype=np.float32), 24_000)
    reset_cache(folder)
    assert folder.is_dir() and not any(folder.iterdir())
