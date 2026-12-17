"""Two git repos with the same folder name must not share project memories."""

from __future__ import annotations

import json
import subprocess

import pytest

from jeff import cli, gitops


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JEFF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEFF_JOURNAL", str(tmp_path / "journal"))
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "Test")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "test@example.invalid")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["init"]) == 0
    return tmp_path


def repo(path, origin=None):
    path.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    if origin:
        subprocess.run(["git", "-C", str(path), "remote", "add", "origin", origin], check=True)
    else:
        subprocess.run(["git", "-C", str(path), "commit", "-q", "--allow-empty", "-m", "first"], check=True)
    return path


def log(capsys, title):
    capsys.readouterr()
    assert cli.main(["log", "--type", "fact", "--title", title, "--body", "b", "--scope", "project", "--apply"]) == 0


def recall(capsys, q):
    capsys.readouterr()
    assert cli.main(["recall", q, "--json"]) == 0
    return json.loads(capsys.readouterr().out)


def test_same_folder_name_different_repos_do_not_share(env, capsys, monkeypatch):
    a = repo(env / "work" / "api", "git@github.com:acme/api.git")
    b = repo(env / "play" / "api", "https://github.com/someone/api")
    monkeypatch.chdir(a)
    log(capsys, "Billing service uses gRPC")
    monkeypatch.chdir(b)
    assert recall(capsys, "billing grpc")["results"] == []  # the other `api` is invisible
    log(capsys, "Toy api uses Flask")
    assert recall(capsys, "flask")["scopes"][1].startswith("project:api-")
    monkeypatch.chdir(a)
    r = recall(capsys, "billing grpc flask")
    assert [h["title"] for h in r["results"]] == ["Billing service uses gRPC"] and r["scopes"][1] == "project:api"


def test_clones_agree_on_identity(env):
    ssh = repo(env / "x", "git@github.com:Acme/API.git")
    https = repo(env / "y", "https://user:token@github.com/acme/api/")
    local = repo(env / "z")
    assert gitops.repo_identity(ssh) == gitops.repo_identity(https)
    assert gitops.repo_identity(local) and gitops.repo_identity(local) != gitops.repo_identity(ssh)


def test_memories_from_before_repo_ids_keep_the_plain_name(env, capsys, monkeypatch):
    a = repo(env / "one" / "api", "git@github.com:acme/api.git")
    monkeypatch.chdir(a)
    assert cli.main(["log", "--type", "fact", "--title", "Old api note", "--body", "b", "--scope", "project",
                     "--project", "api", "--apply"]) == 0  # explicit --project: no repo id recorded
    b = repo(env / "two" / "api", "git@github.com:other/api.git")
    monkeypatch.chdir(b)
    assert recall(capsys, "old api note")["scopes"][1] == "project:api"  # unknown owner: shared, as before
