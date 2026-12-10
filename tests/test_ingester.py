import pytest
from src.ingester.jsonl_reader import read_vaultmind_logs
from src.ingester.normalizer import normalize_event, NormalizedEvent

def test_read_vaultmind_logs(tmp_path):
    log_file = tmp_path / "test.jsonl"
    log_file.write_text('{"action": "read", "tool": "file"}\n')
    
    logs = list(read_vaultmind_logs(str(log_file)))
    assert len(logs) == 1
    assert logs[0]['action'] == 'read'

def test_normalize_event():
    raw_vaultmind_log = {
        "timestamp": "2026-06-16T10:00:00Z",
        "agent_id": "agent-123",
        "action": "read",
        "tool": "file_reader",
        "path": "/data/sensitive.csv",
        "decision": "allow"
    }
    
    normalized = normalize_event(raw_vaultmind_log)
    assert isinstance(normalized, NormalizedEvent)
    assert normalized.agent_id == "agent-123"
    assert normalized.action_type == "read"
    assert normalized.tool_name == "file_reader"
    assert normalized.resource == "/data/sensitive.csv"
    assert normalized.outcome == "allow"
    assert normalized.metadata == raw_vaultmind_log

def test_normalize_event_fallback():
    raw_generic_log = {
        "time": "2026-06-16T10:05:00Z",
        "agent": "agent-456",
        "action_type": "write",
        "tool_name": "db_writer",
        "resource": "users_table",
        "outcome": "deny"
    }
    
    normalized = normalize_event(raw_generic_log)
    assert normalized.agent_id == "agent-456"
    assert normalized.action_type == "write"
    assert normalized.tool_name == "db_writer"
    assert normalized.resource == "users_table"
    assert normalized.outcome == "deny"


def test_jsonl_skips_non_objects_and_keeps_valid_events(tmp_path, caplog):
    log_file = tmp_path / "mixed.jsonl"
    log_file.write_text('null\n{"action":"read"}\n[]\n"notice"\n{"action":"write"}\n', encoding="utf-8")
    assert [item["action"] for item in read_vaultmind_logs(str(log_file))] == ["read", "write"]
    assert caplog.text.count("Skipping non-object JSON line") == 3


def test_generate_mock_handles_mixed_jsonl(tmp_path):
    from click.testing import CliRunner
    from src.cli import cli

    log_file = tmp_path / "logs.jsonl"
    log_file.write_text('null\n{"action":"read", "tool":"file_reader"}\n[]\n', encoding="utf-8")
    result = CliRunner().invoke(cli, ["generate", "--mock", "--input", str(log_file), "--format", "yaml"])
    assert result.exit_code == 0, result.exception
    assert "Loaded 1 events" in result.output
    assert "Generated YAML Policy" in result.output
