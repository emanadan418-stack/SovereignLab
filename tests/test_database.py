"""Tests for SQLite persistence and exports."""
import pytest
import tempfile
from pathlib import Path
from src.storage.database import init_db, save_experiment, list_experiments, get_experiment
from src.exports.exporter import to_csv, to_json, to_markdown


@pytest.fixture
def tmp_db(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    return db


def test_init_db_creates_file(tmp_db):
    assert tmp_db.exists()


def test_save_and_retrieve(tmp_db):
    exp_id = save_experiment(
        name="test-exp",
        model="llama3.2:3b",
        user_prompt="hello",
        raw_response="world",
        db_path=tmp_db,
    )
    assert exp_id > 0
    exp = get_experiment(exp_id, db_path=tmp_db)
    assert exp is not None
    assert exp["name"] == "test-exp"
    assert exp["model"] == "llama3.2:3b"
    assert exp["user_prompt"] == "hello"
    assert exp["raw_response"] == "world"


def test_save_multiple_no_overwrite(tmp_db):
    id1 = save_experiment(name="exp1", model="a", db_path=tmp_db)
    id2 = save_experiment(name="exp2", model="b", db_path=tmp_db)
    assert id1 != id2
    exps = list_experiments(db_path=tmp_db)
    assert len(exps) == 2


def test_list_newest_first(tmp_db):
    save_experiment(name="first", model="a", db_path=tmp_db)
    save_experiment(name="second", model="b", db_path=tmp_db)
    exps = list_experiments(db_path=tmp_db)
    # newest first
    assert exps[0]["name"] == "second"
    assert exps[1]["name"] == "first"


def test_save_with_eval_scores(tmp_db):
    exp_id = save_experiment(
        name="eval-test",
        model="x",
        eval_scores={"rouge1": 0.5, "rouge2": 0.3},
        db_path=tmp_db,
    )
    exp = get_experiment(exp_id, db_path=tmp_db)
    assert exp["eval_scores"]["rouge1"] == 0.5


def test_save_with_perf_metrics(tmp_db):
    exp_id = save_experiment(
        name="perf-test",
        model="x",
        perf_metrics={"tokens_per_second": 12.5},
        db_path=tmp_db,
    )
    exp = get_experiment(exp_id, db_path=tmp_db)
    assert exp["perf_metrics"]["tokens_per_second"] == 12.5


def test_export_csv(tmp_db):
    save_experiment(name="csv-test", model="x", db_path=tmp_db)
    exps = list_experiments(db_path=tmp_db)
    csv_str = to_csv(exps)
    assert "csv-test" in csv_str
    assert "name" in csv_str  # header


def test_export_json(tmp_db):
    save_experiment(name="json-test", model="x", db_path=tmp_db)
    exps = list_experiments(db_path=tmp_db)
    json_str = to_json(exps)
    import json
    data = json.loads(json_str)
    assert isinstance(data, list)
    assert data[0]["name"] == "json-test"


def test_export_markdown(tmp_db):
    save_experiment(name="md-test", model="y", db_path=tmp_db)
    exps = list_experiments(db_path=tmp_db)
    md = to_markdown(exps)
    assert "md-test" in md
    assert "|" in md  # table format
