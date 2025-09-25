from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.routers import auth, users, courses, enrollments, assignments, submissions, quizzes
from app.db.session import engine
from app.db.base import Base


from app.models import user as _m_user
from app.models import course as _m_course
from app.models import enrollment as _m_enr
from app.models import assignment as _m_asg
from app.models import quiz as _m_quiz

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="Mini LMS", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(enrollments.router)
app.include_router(assignments.router)
app.include_router(submissions.router)
app.include_router(quizzes.router) 

@app.get("/health")
def health():
    return {"status": "ok"}
