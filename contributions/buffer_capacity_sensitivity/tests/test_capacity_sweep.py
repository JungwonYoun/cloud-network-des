from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contributions.buffer_capacity_sensitivity.run_capacity_sweep import run_case


def test_capacity_sweep_records_total_system_capacity():
    result = run_case(
        capacity_k=4,
        traffic_name="nominal",
        replication=1,
        seed=123456,
        warmup=25.0,
        observation=250.0,
    )
    assert result["capacity_mode"] == "total_system"
    assert result["capacity_k"] == 4
    assert result["node3_waiting_capacity"] == 0
    assert result["packet_conservation_passed"] is True
    assert result["drainage_passed"] is True
