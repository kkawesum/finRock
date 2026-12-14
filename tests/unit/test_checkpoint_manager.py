from src.state.checkpoint_manager import (
    CheckpointManager
)


def test_checkpoint_persistence(tmp_path):

    db_path = str(
        tmp_path / "checkpoints.db"
    )

    manager = CheckpointManager(db_path)

    assert manager.get(
        "alpha_vantage",
        "AAPL"
    ) is None

    manager.save(
        "alpha_vantage",
        "AAPL",
        "2026-12-10"
    )

    new_manager = CheckpointManager(db_path)

    assert new_manager.get(
        "alpha_vantage",
        "AAPL"
    ) == "2026-12-10"