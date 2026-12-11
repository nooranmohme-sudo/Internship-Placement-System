from unittest.mock import patch

from data import database


def prepare_without_samples():
    """Start isolated workflow tests with their own students and applications."""
    with patch.object(database, "seed_demo_data"), patch.object(database, "add_new_placements"):
        database.prepare_database()
