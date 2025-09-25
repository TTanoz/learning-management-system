# Mini LMS (Learning Management System)

A lightweight **Learning Management System** built with **FastAPI**, **SQLAlchemy**, and **Pydantic**.  
Supports authentication, role-based access (teachers & students), course management, enrollments, assignments, submissions, and quizzes.

---

## ✨ Features

- **Authentication & Authorization**
  - JWT-based auth (`/auth/register`, `/auth/login`)
  - Role-based access: `teacher` and `student`

- **Course Management**
  - Teachers can create, update, delete courses
  - Students can list and enroll in courses

- **Enrollments**
  - Students enroll into courses
  - Teachers see enrolled students

- **Assignments & Submissions**
  - Teachers create assignments
  - Students submit work, teachers grade

- **Quizzes**
  - Teachers create quizzes with multiple-choice questions (4 choices each, exactly 1 correct)
  - Students take quizzes and receive scores
  - Teachers view submissions

- **Testing**
  - Includes `pytest` tests for auth, users, courses, enrollments, assignments, submissions, and quizzes

---

## 🛠️ Tech Stack

- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [Pydantic](https://docs.pydantic.dev/)
- [PostgreSQL](https://www.postgresql.org/)
- [SQLite](https://www.sqlite.org/) (used for testing)
- [Pytest](https://docs.pytest.org/)

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/TTanoz/learning-management-system.git
cd learning-management-system
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
.venv\Scripts\activate    # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

Create a `.env` file in the root directory:

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/mini_lms
SECRET_KEY=supersecretkey
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### 5. Run the application

```bash
uvicorn app.main:app --reload
```

Visit the interactive API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🧪 Running Tests

```bash
TESTING=1 PYTHONPATH=. pytest -vv
```

---

## 📂 Project Structure

```
app/
  core/           # config, security
  db/             # database session, base
  models/         # SQLAlchemy models
  schemas/        # Pydantic schemas
  routers/        # API routers
  deps.py         # dependencies (current user, etc.)
tests/            # pytest test suite
```

---

## 👤 Author

**[TTanoz](https://github.com/TTanoz)**
