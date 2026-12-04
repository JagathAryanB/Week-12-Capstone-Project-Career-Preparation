"""Tests for analytics, CSV/PDF exports, integrations, WebSockets, and performance."""

import time


def test_analytics_exports_integrations_and_websockets(client, auth_headers):
    # Create project & task
    proj = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Analytics Demo", "key": "ANL1", "description": "Metrics test"},
    ).json()
    pid = proj["id"]

    client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "project_id": pid,
            "title": "Prepare burndown data",
            "status": "done",
            "priority": "high",
            "story_points": 5,
            "due_date": "2026-12-20",
        },
    )

    # Overview & project analytics (including cached second call)
    ov = client.get("/api/v1/analytics/overview", headers=auth_headers)
    assert ov.status_code == 200
    assert ov.json()["total_tasks"] >= 1

    an1 = client.get(f"/api/v1/analytics/projects/{pid}", headers=auth_headers)
    an2 = client.get(f"/api/v1/analytics/projects/{pid}", headers=auth_headers)
    assert an1.status_code == 200
    assert an1.json() == an2.json()
    assert len(an1.json()["burndown"]) == 7

    # CSV and PDF exports
    csv_res = client.get(f"/api/v1/projects/{pid}/export/csv", headers=auth_headers)
    assert csv_res.status_code == 200
    assert "Prepare burndown data" in csv_res.text

    pdf_res = client.get(f"/api/v1/projects/{pid}/export/pdf", headers=auth_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-1.4")

    # Integration & iCal feed
    integ = client.post(
        "/api/v1/integrations",
        headers=auth_headers,
        json={
            "project_id": pid,
            "provider": "slack",
            "endpoint_url": "https://hooks.slack.com/services/T000/B000/XXX",
            "secret_hint": "slack-demo",
        },
    )
    assert integ.status_code == 201
    iid = integ.json()["id"]

    ping = client.post(f"/api/v1/integrations/{iid}/test", headers=auth_headers)
    assert ping.status_code == 200
    assert ping.json()["status"] == "dispatched"

    ics = client.get(f"/api/v1/integrations/projects/{pid}/calendar.ics", headers=auth_headers)
    assert ics.status_code == 200
    assert "BEGIN:VCALENDAR" in ics.text

    # WebSocket real-time project channel & user notifications channel
    token = auth_headers["Authorization"].split(" ")[1]
    with client.websocket_connect(f"/ws/projects/{pid}?token={token}") as ws:
        hello = ws.receive_json()
        assert hello["event"] == "connected"
        ws.send_json({"event": "ping", "user": "leaddev"})
        echoed = ws.receive_json()
        assert echoed["event"] == "ping"

    with client.websocket_connect(f"/ws/notifications?token={token}") as nws:
        nhello = nws.receive_json()
        assert nhello["event"] == "notifications_connected"

    # Notifications read & integrations list/delete
    assert len(client.get(f"/api/v1/integrations?project_id={pid}", headers=auth_headers).json()) == 1
    assert client.delete(f"/api/v1/integrations/{iid}", headers=auth_headers).status_code == 204
    assert client.post("/api/v1/notifications/read-all", headers=auth_headers).status_code == 200

    # Readiness & Prometheus metrics
    assert client.get("/ready").status_code == 200
    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "taskflow_uptime_seconds" in metrics.text


def test_task_api_performance_smoke(client, auth_headers):
    proj = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Perf Bench", "key": "PERF1", "description": "Performance"},
    ).json()
    pid = proj["id"]

    start = time.perf_counter()
    for idx in range(15):
        res = client.post(
            "/api/v1/tasks",
            headers=auth_headers,
            json={"project_id": pid, "title": f"Perf Task {idx}", "story_points": 2},
        )
        assert res.status_code == 201
    list_res = client.get(f"/api/v1/tasks?project_id={pid}", headers=auth_headers)
    elapsed = time.perf_counter() - start
    assert list_res.status_code == 200
    assert len(list_res.json()) == 15
    assert elapsed < 5.0
