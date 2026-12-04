"""Integration tests for projects, RBAC, Kanban tasks, workflows, @mentions, docs, and uploads."""


def _create_project(client, headers, key="CAP1"):
    resp = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Capstone Alpha",
            "key": key,
            "description": "Full-stack project",
            "start_date": "2026-12-01",
            "target_date": "2026-12-28",
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_project_crud_rbac_and_membership(client, auth_headers, teammate_headers):
    project = _create_project(client, auth_headers, "RBAC1")
    pid = project["id"]

    # Teammate cannot access project before being added
    forbidden = client.get(f"/api/v1/projects/{pid}", headers=teammate_headers)
    assert forbidden.status_code == 403

    # Add teammate as member
    add = client.post(
        f"/api/v1/projects/{pid}/members",
        headers=auth_headers,
        json={"username_or_email": "teammate", "role": "member"},
    )
    assert add.status_code == 201

    # Now teammate can access project
    allowed = client.get(f"/api/v1/projects/{pid}", headers=teammate_headers)
    assert allowed.status_code == 200

    # Teammate cannot delete owner's project
    del_forbidden = client.delete(f"/api/v1/projects/{pid}", headers=teammate_headers)
    assert del_forbidden.status_code == 403

    # Owner can update and delete
    upd = client.patch(
        f"/api/v1/projects/{pid}",
        headers=auth_headers,
        json={"name": "Capstone Updated"},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Capstone Updated"

    # List projects, members, and activity
    assert len(client.get("/api/v1/projects", headers=auth_headers).json()) >= 1
    assert len(client.get(f"/api/v1/projects/{pid}/members", headers=auth_headers).json()) >= 2
    assert len(client.get(f"/api/v1/projects/{pid}/activity", headers=auth_headers).json()) >= 1

    # Delete project
    del_ok = client.delete(f"/api/v1/projects/{pid}", headers=auth_headers)
    assert del_ok.status_code == 204
    assert client.get(f"/api/v1/projects/{pid}", headers=auth_headers).status_code == 404


def test_tasks_workflows_search_comments_and_attachments(client, auth_headers, teammate_headers):
    project = _create_project(client, auth_headers, "TASK1")
    pid = project["id"]

    # Add teammate so @mention notification resolves
    client.post(
        f"/api/v1/projects/{pid}/members",
        headers=auth_headers,
        json={"username_or_email": "teammate", "role": "member"},
    )

    # Create workflow rules
    wf1 = client.post(
        f"/api/v1/projects/{pid}/workflows",
        headers=auth_headers,
        json={
            "name": "Tag shipped on done",
            "trigger_status": "done",
            "action_type": "add_tag",
            "action_value": "shipped",
        },
    )
    assert wf1.status_code == 201

    # Create task
    t_resp = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "project_id": pid,
            "title": "Implement FastAPI WebSocket router",
            "description": "Real-time notifications for @teammate",
            "status": "todo",
            "priority": "high",
            "story_points": 5,
            "tags": ["backend"],
        },
    )
    assert t_resp.status_code == 201
    task = t_resp.json()

    # Search & filter tasks
    search = client.get(
        f"/api/v1/tasks?project_id={pid}&search=WebSocket&tag=backend",
        headers=auth_headers,
    )
    assert search.status_code == 200
    assert len(search.json()) == 1

    # Move task to done -> workflow rule should append "shipped" tag
    moved = client.post(
        f"/api/v1/tasks/{task['id']}/move",
        headers=auth_headers,
        json={"status": "done", "position": 0},
    )
    assert moved.status_code == 200
    assert moved.json()["status"] == "done"
    assert "shipped" in moved.json()["tags"]

    # Add comment with @mention and check teammate notification
    c_resp = client.post(
        f"/api/v1/tasks/{task['id']}/comments",
        headers=auth_headers,
        json={"body": "Please verify @teammate"},
    )
    assert c_resp.status_code == 201
    notifs = client.get("/api/v1/notifications", headers=teammate_headers)
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 1

    # File upload & download
    up = client.post(
        f"/api/v1/tasks/{task['id']}/attachments",
        headers=auth_headers,
        files={"file": ("spec.txt", b"TaskFlow specification file", "text/plain")},
    )
    assert up.status_code == 201
    att_id = up.json()["id"]

    dl = client.get(
        f"/api/v1/tasks/{task['id']}/attachments/{att_id}/download",
        headers=auth_headers,
    )
    assert dl.status_code == 200
    assert dl.content == b"TaskFlow specification file"

    # Disallowed extension blocked
    bad_up = client.post(
        f"/api/v1/tasks/{task['id']}/attachments",
        headers=auth_headers,
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    assert bad_up.status_code == 400

    # Collaborative document creation & update
    doc = client.post(
        f"/api/v1/projects/{pid}/documents",
        headers=auth_headers,
        json={"title": "Sprint Notes", "content": "# Initial"},
    )
    assert doc.status_code == 201
    doc_id = doc.json()["id"]
    doc_upd = client.patch(
        f"/api/v1/projects/{pid}/documents/{doc_id}",
        headers=teammate_headers,
        json={"content": "# Updated by teammate"},
    )
    assert doc_upd.status_code == 200
    assert "teammate" in doc_upd.json()["content"]
    assert len(client.get(f"/api/v1/projects/{pid}/documents", headers=auth_headers).json()) == 1

    # Additional workflow rules (set_priority + notify_owner), task PATCH, GET, DELETE, comments list, attachments list
    client.post(
        f"/api/v1/projects/{pid}/workflows",
        headers=auth_headers,
        json={
            "name": "Escalate review",
            "trigger_status": "review",
            "action_type": "set_priority",
            "action_value": "urgent",
        },
    )
    client.post(
        f"/api/v1/projects/{pid}/workflows",
        headers=auth_headers,
        json={
            "name": "Notify owner on review",
            "trigger_status": "review",
            "action_type": "notify_owner",
            "action_value": "",
        },
    )
    assert len(client.get(f"/api/v1/projects/{pid}/workflows", headers=auth_headers).json()) == 3

    patched = client.patch(
        f"/api/v1/tasks/{task['id']}",
        headers=auth_headers,
        json={"status": "review", "title": "Updated WS Task"},
    )
    assert patched.status_code == 200
    assert patched.json()["priority"] == "urgent"

    assert client.get(f"/api/v1/tasks/{task['id']}", headers=auth_headers).status_code == 200
    assert len(client.get(f"/api/v1/tasks/{task['id']}/comments", headers=auth_headers).json()) == 1
    assert len(client.get(f"/api/v1/tasks/{task['id']}/attachments", headers=auth_headers).json()) == 1
    assert client.delete(f"/api/v1/tasks/{task['id']}", headers=auth_headers).status_code == 204
