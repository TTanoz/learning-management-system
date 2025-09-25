from app.models.user import Roles

def _mk_course(client, auth_headers, title="QCourse"):
    t = auth_headers(role=Roles.teacher, email="tquiz@ex.com", password="x")
    rc = client.post(
        "/courses",
        headers=t,
        json={"title": title, "description": "", "capacity": None, "start_date": None, "end_date": None},
    )
    assert rc.status_code == 201, rc.text
    return t, rc.json()["id"]

def _mk_question(text: str, order: int, correct_index: int = 1):
    
    choices = []
    for i in range(4):
        choices.append({"text": f"{text} ch{i+1}", "is_correct": (i == correct_index)})
    return {"text": text, "order": order, "choices": choices}

def _mk_quiz_payload(course_id: int, title="Quiz 1", due_at=None, q_count=2):
    qs = [_mk_question(f"Q{i+1}?", order=i + 1, correct_index=1) for i in range(q_count)]
    return {
        "course_id": course_id,
        "title": title,
        "description": "",
        "due_at": due_at,
        "questions": qs,
    }

def test_quiz_create_publish_submit_flow(client, auth_headers):
    teacher, course_id = _mk_course(client, auth_headers)

    payload = _mk_quiz_payload(course_id, title="Quiz 1")
    r = client.post("/quizzes", headers=teacher, json=payload)
    assert r.status_code == 201, r.text
    quiz_id = r.json()["id"]

    r2 = client.post(f"/quizzes/{quiz_id}/publish", headers=teacher)
    assert r2.status_code == 200 and r2.json()["is_published"] is True


    student = auth_headers(role=Roles.student, email="squiz@ex.com", password="x")
    assert client.post("/enrollments", headers=student, json={"course_id": course_id}).status_code == 201

    qs = client.get(f"/quizzes/{quiz_id}/questions", headers=student).json()
    answers = []
    for q in qs:
        ch = client.get(f"/quizzes/questions/{q['id']}/choices", headers=student).json()
        right = next(c for c in ch if c["is_correct"])
        answers.append({"question_id": q["id"], "choice_id": right["id"]})

    sub = client.post(f"/quizzes/{quiz_id}/submit", headers=student, json=answers)
    assert sub.status_code == 201, sub.text
    assert sub.json()["total_score"] == len(qs)

    ls = client.get(f"/quizzes/{quiz_id}/submissions", headers=teacher)
    assert ls.status_code == 200 and len(ls.json()) == 1

def test_quiz_requires_exactly_four_choices(client, auth_headers):
    teacher, course_id = _mk_course(client, auth_headers)

    bad_q = {
        "text": "Too few",
        "order": 1,
        "choices": [
            {"text": "A", "is_correct": False},
            {"text": "B", "is_correct": True},
            {"text": "C", "is_correct": False},
        ],
    }
    payload = {
        "course_id": course_id,
        "title": "Bad Quiz",
        "description": "",
        "due_at": None,
        "questions": [bad_q],
    }
    r = client.post("/quizzes", headers=teacher, json=payload)
    assert r.status_code == 400
    assert "four choices" in r.json()["detail"].lower()

def test_quiz_requires_exactly_one_correct_choice(client, auth_headers):
    teacher, course_id = _mk_course(client, auth_headers)

    q = _mk_question("One correct only", order=1, correct_index=0)
    q["choices"][2]["is_correct"] = True
    payload = {"course_id": course_id, "title": "Two Correct", "description": "", "due_at": None, "questions": [q]}
    r = client.post("/quizzes", headers=teacher, json=payload)
    assert r.status_code == 400
    assert "exactly one" in r.json()["detail"].lower()

def test_list_visibility_published_only_for_students(client, auth_headers):
    teacher, course_id = _mk_course(client, auth_headers)
    student = auth_headers(role=Roles.student, email="s@ex.com", password="x")
    assert client.post("/enrollments", headers=student, json={"course_id": course_id}).status_code == 201

    q1 = client.post("/quizzes", headers=teacher, json=_mk_quiz_payload(course_id, title="Q1")).json()
    q2 = client.post("/quizzes", headers=teacher, json=_mk_quiz_payload(course_id, title="Q2")).json()
    client.post(f"/quizzes/{q2['id']}/publish", headers=teacher)

    lst_student = client.get(f"/quizzes/courses/{course_id}", headers=student)
    assert lst_student.status_code == 200
    titles = {q["title"] for q in lst_student.json()}
    assert "Q2" in titles and "Q1" not in titles

    lst_teacher = client.get(f"/quizzes/courses/{course_id}", headers=teacher)
    t_titles = {q["title"] for q in lst_teacher.json()}
    assert "Q1" in t_titles and "Q2" in t_titles

def test_unpublished_quiz_not_accessible_to_students(client, auth_headers):
    teacher, course_id = _mk_course(client, auth_headers)
    q = client.post("/quizzes", headers=teacher, json=_mk_quiz_payload(course_id)).json()

    student = auth_headers(role=Roles.student, email="s2@ex.com", password="x")
    client.post("/enrollments", headers=student, json={"course_id": course_id})


    res = client.get(f"/quizzes/{q['id']}/questions", headers=student)
    assert res.status_code == 403


def test_submit_validates_choice_belongs_to_question(client, auth_headers):
    teacher, course_id = _mk_course(client, auth_headers)
    q = client.post("/quizzes", headers=teacher, json=_mk_quiz_payload(course_id)).json()
    client.post(f"/quizzes/{q['id']}/publish", headers=teacher)

    student = auth_headers(role=Roles.student, email="s4@ex.com", password="x")
    client.post("/enrollments", headers=student, json={"course_id": course_id})

    qs = client.get(f"/quizzes/{q['id']}/questions", headers=student).json()
    q1_id, q2_id = qs[0]["id"], qs[1]["id"]
    ch1 = client.get(f"/quizzes/questions/{q1_id}/choices", headers=student).json()
    ch2 = client.get(f"/quizzes/questions/{q2_id}/choices", headers=student).json()

    wrong_answer = [
        {"question_id": q1_id, "choice_id": ch2[0]["id"]},
        {"question_id": q2_id, "choice_id": ch2[1]["id"]},
    ]
    res = client.post(f"/quizzes/{q['id']}/submit", headers=student, json=wrong_answer)
    assert res.status_code == 400
    assert "does not belong to question" in res.json()["detail"]

def test_student_must_be_enrolled_to_submit(client, auth_headers):
    teacher, course_id = _mk_course(client, auth_headers)
    q = client.post("/quizzes", headers=teacher, json=_mk_quiz_payload(course_id)).json()
    client.post(f"/quizzes/{q['id']}/publish", headers=teacher)

    s = auth_headers(role=Roles.student, email="s5@ex.com", password="x")
    qs = client.get(f"/quizzes/{q['id']}/questions", headers=s).json()
    ch = client.get(f"/quizzes/questions/{qs[0]['id']}/choices", headers=s).json()
    res = client.post(f"/quizzes/{q['id']}/submit", headers=s, json=[{"question_id": qs[0]["id"], "choice_id": ch[0]["id"]}])
    assert res.status_code == 403
