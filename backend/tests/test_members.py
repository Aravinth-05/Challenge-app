"""API tests for listing and removing members. Uses a throwaway in-memory database."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import DailyAnswer, User
from app.seed import seed


@pytest.fixture()
def env():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    with Session() as db:
        seed(db)

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app), Session
    app.dependency_overrides.clear()


def signup(client, name):
    r = client.post("/api/auth/signup", json={"name": name, "password": "pass1234"})
    assert r.status_code == 200, r.text
    data = r.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['token']}"}


def test_owner_can_list_members(env):
    client, _ = env
    _, owner = signup(client, "Owner")
    signup(client, "Friend")
    r = client.get("/api/members", headers=owner)
    assert r.status_code == 200
    assert [m["name"] for m in r.json()] == ["Owner", "Friend"]


def test_non_owner_cannot_list_or_remove(env):
    client, _ = env
    owner_id, _ = signup(client, "Owner")
    _, friend = signup(client, "Friend")
    assert client.get("/api/members", headers=friend).status_code == 403
    assert client.delete(f"/api/members/{owner_id}", headers=friend).status_code == 403


def test_remove_member_deletes_user_and_answers(env):
    client, Session = env
    _, owner = signup(client, "Owner")
    friend_id, friend = signup(client, "Friend")
    client.post(
        "/api/poll/submit",
        headers=friend,
        json={"answers": [{"question_id": 1, "answer": False}]},
    )

    r = client.delete(f"/api/members/{friend_id}", headers=owner)
    assert r.status_code == 200
    assert r.json()["removed"] == "Friend"

    with Session() as db:
        assert db.get(User, friend_id) is None
        assert db.query(DailyAnswer).filter(DailyAnswer.user_id == friend_id).count() == 0

    # removed user's old login stops working
    assert client.get("/api/auth/me", headers=friend).status_code == 401
    # and they are gone from the leaderboard
    names = [row["name"] for row in client.get("/api/leaderboard", headers=owner).json()]
    assert names == ["Owner"]


def test_owner_cannot_be_removed(env):
    client, _ = env
    owner_id, owner = signup(client, "Owner")
    r = client.delete(f"/api/members/{owner_id}", headers=owner)
    assert r.status_code == 400


def test_remove_unknown_member_is_404(env):
    client, _ = env
    _, owner = signup(client, "Owner")
    assert client.delete("/api/members/999", headers=owner).status_code == 404


def test_removal_frees_a_spot_under_the_cap(env):
    client, _ = env
    _, owner = signup(client, "Owner")
    friend_id, _ = signup(client, "Friend")
    assert client.patch("/api/settings", headers=owner, json={"member_cap": 2}).status_code == 200

    full = client.post("/api/auth/signup", json={"name": "Late", "password": "pass1234"})
    assert full.status_code == 403

    client.delete(f"/api/members/{friend_id}", headers=owner)
    ok = client.post("/api/auth/signup", json={"name": "Late", "password": "pass1234"})
    assert ok.status_code == 200
