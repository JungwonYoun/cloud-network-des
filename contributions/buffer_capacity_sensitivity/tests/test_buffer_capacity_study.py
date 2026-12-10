from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.network import resolve_queue_capacity
from contributions.buffer_capacity_sensitivity.run_experiment import run_one


def test_capacity_modes_represent_distinct_total_limits():
    assert resolve_queue_capacity(15, 4, "total_system") == 11
    assert resolve_queue_capacity(15, 4, "waiting_buffer") == 15


def test_smoke_replication_is_valid_and_records_capacity():
    result = run_one(
        mode="total_system",
        replication=1,
        seed=98765,
        warmup_time=50.0,
        observation_time=500.0,
    )
    assert result["node3_waiting_capacity"] == 11
    assert result["node3_total_capacity"] == 15
    assert result["packet_conservation_passed"] is True
    assert result["complete_drainage_passed"] is True
