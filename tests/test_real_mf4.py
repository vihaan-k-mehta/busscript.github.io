"""MF4 recordings made by a real logger (CSS Electronics CANedge), not written by Busscript. See data/canedge."""
import collections
import shutil
from pathlib import Path

import pytest
from asammdf import MDF

from core.files import read_log

DATA = Path(__file__).parent / "data" / "canedge"


def direct(path):
    """The frames as asammdf itself reads them, to compare against."""
    frames = []
    with MDF(path) as mdf:
        for number, group in enumerate(mdf.groups):
            if not group.channel_group.cycles_nr or "CAN_DataFrame" not in [c.name for c in group.channels]:
                continue
            rows = mdf.get("CAN_DataFrame", group=number).samples
            for can_id, ide, length, data in zip(rows["CAN_DataFrame.ID"], rows["CAN_DataFrame.IDE"],
                                                 rows["CAN_DataFrame.DataLength"], rows["CAN_DataFrame.DataBytes"]):
                frames.append((int(can_id) & 0x1FFFFFFF, bool(ide), bytes(data[:length])))
    return frames


@pytest.mark.parametrize("name,count,ids,extended", [
    ("canedge_two_channels.MF4", 5588, 12, False),
    ("canedge_j1939.MF4", 1815, 16, True),
])
def test_opens_a_real_logger_recording_frame_for_frame(tmp_path, name, count, ids, extended):
    path = tmp_path / name
    shutil.copy(DATA / name, path)
    view = read_log(path, name, lambda n: f"can{n}")
    assert len(view.frames) == count and len(view.by_id) == ids and view.channels == {"can1", "can2"}
    assert all(f.ext is extended for f in view.frames)
    times = [f.ts for f in view.frames]
    assert times[0] == 0.0 and times == sorted(times) and times[-1] > 60
    assert collections.Counter((f.can_id, f.ext, f.data) for f in view.frames) == collections.Counter(direct(path))
