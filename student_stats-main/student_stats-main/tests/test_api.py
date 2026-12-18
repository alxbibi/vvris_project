from app.models.students import Students


def test_list_students_requiers_login(client):
    response = client.get("/students", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"

def test_create_student_saves_data(admin_client, db_session, student_payload):
    response = admin_client.post("/api/students/", json=student_payload)

    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], **student_payload}

    saved_student = db_session.get(Students, body["id"])
    assert saved_student is not None
