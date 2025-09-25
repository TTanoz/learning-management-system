from typing import Annotated
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User, Roles
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.quiz import Quiz, Question, Choice, QuizSubmission, QuizAnswer
from app.schemas.quiz import (
    QuizCreate, QuizRead, QuestionRead, ChoiceRead, SubmissionRead, AnswerIn
)

router = APIRouter(prefix="/quizzes", tags=["quizzes"])

def require_teacher(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.teacher:
        raise HTTPException(status_code=403, detail="Only teachers can perform this action")
    return me

def require_student(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.student:
        raise HTTPException(status_code=403, detail="Only students can perform this action")
    return me

@router.post("", response_model=QuizRead, status_code=status.HTTP_201_CREATED)
def create_quiz(
    payload: QuizCreate,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    course = db.get(Course, payload.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    for q in payload.questions:
        if len(q.choices) != 4:
            raise HTTPException(status_code=400, detail="Each question must have four choices")
        if sum(1 for c in q.choices if c.is_correct) != 1:
            raise HTTPException(status_code=400, detail="Each question must have exactly one correct choice")

    quiz = Quiz(
        course_id=course.id,
        title=payload.title,
        description=payload.description,
        due_at=payload.due_at,
        is_published=False,
    )
    db.add(quiz)
    db.flush()

    for q in payload.questions:
        question = Question(quiz_id=quiz.id, text=q.text, order=q.order)
        db.add(question)
        db.flush()
        for ch in q.choices:
            choice = Choice(question_id=question.id, text=ch.text, is_correct=ch.is_correct)
            db.add(choice)

    db.commit()
    db.refresh(quiz)
    return quiz

@router.post("/{quiz_id}/publish", response_model=QuizRead)
def publish_quiz(
    quiz_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    q = db.get(Quiz, quiz_id)
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found")
    course = db.get(Course, q.course_id)
    if not course or course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    q.is_published = True
    db.add(q); db.commit(); db.refresh(q)
    return q

@router.post("/{quiz_id}/unpublish", response_model=QuizRead)
def unpublish_quiz(
    quiz_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    q = db.get(Quiz, quiz_id)
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found")
    course = db.get(Course, q.course_id)
    if not course or course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    q.is_published = False
    db.add(q); db.commit(); db.refresh(q)
    return q

@router.get("/courses/{course_id}", response_model=list[QuizRead])
def list_quizzes_for_course(
    course_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(get_current_user)],
):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    q = db.query(Quiz).filter(Quiz.course_id == course_id)

    if me.role == Roles.teacher and course.teacher_id == me.id:
        return q.order_by(Quiz.id.desc()).all()
    else:
        return q.filter(Quiz.is_published == True).order_by(Quiz.id.desc()).all() 
    

@router.get("/{quiz_id}/questions", response_model=list[QuestionRead])
def get_quiz_questions(
    quiz_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(get_current_user)],
):
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    course = db.get(Course, quiz.course_id)
    if not quiz.is_published and (me.role != Roles.teacher or course.teacher_id != me.id):
        raise HTTPException(status_code=403, detail="Not allowed")

    return db.query(Question).filter(Question.quiz_id == quiz_id).order_by(Question.order.asc()).all()

@router.get("/questions/{question_id}/choices", response_model=list[ChoiceRead])
def get_question_choices(
    question_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(get_current_user)],
):
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    quiz = db.get(Quiz, q.quiz_id)
    course = db.get(Course, quiz.course_id) if quiz else None
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if not quiz.is_published and (me.role != Roles.teacher or course.teacher_id != me.id):
        raise HTTPException(status_code=403, detail="Not allowed")

    return db.query(Choice).filter(Choice.question_id == question_id).order_by(Choice.id.asc()).all()

@router.post("/{quiz_id}/submit", response_model=SubmissionRead, status_code=status.HTTP_201_CREATED)
def submit_quiz(
    quiz_id: int,
    answers: list[AnswerIn],
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_student)],
):
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if not quiz.is_published:
        raise HTTPException(status_code=403, detail="Quiz is not published")
    if quiz.due_at and datetime.now(timezone.utc) > quiz.due_at:
        raise HTTPException(status_code=409, detail="Deadline passed")

    enr = (
        db.query(Enrollment)
        .filter(Enrollment.user_id == me.id, Enrollment.course_id == quiz.course_id)
        .first()
    )
    if not enr:
        raise HTTPException(status_code=403, detail="You are not enrolled to this course")

    already = (
        db.query(QuizSubmission)
        .filter(QuizSubmission.quiz_id == quiz.id, QuizSubmission.student_id == me.id)
        .first()
    )
    if already:
        raise HTTPException(status_code=409, detail="Already submitted")

    qs = db.query(Question).filter(Question.quiz_id == quiz.id).all()
    q_map = {q.id: q for q in qs}
    if not qs:
        raise HTTPException(status_code=400, detail="Quiz has no questions")

    score = 0
    seen_q = set()
    for ans in answers:
        if ans.question_id not in q_map:
            raise HTTPException(status_code=400, detail=f"Invalid question_id {ans.question_id}")
        if ans.question_id in seen_q:
            raise HTTPException(status_code=400, detail="Duplicate answers for same question")
        seen_q.add(ans.question_id)

        choice = db.get(Choice, ans.choice_id)
        if not choice or choice.question_id != ans.question_id:
            raise HTTPException(status_code=400, detail="choice_id does not belong to question")
        if choice.is_correct:
            score += 1

    sub = QuizSubmission(quiz_id=quiz.id, student_id=me.id, total_score=score)
    db.add(sub); db.flush()

    for ans in answers:
        db.add(QuizAnswer(submission_id=sub.id, question_id=ans.question_id, choice_id=ans.choice_id))

    db.commit(); db.refresh(sub)
    return sub

@router.get("/{quiz_id}/submissions", response_model=list[SubmissionRead])
def list_quiz_submissions(
    quiz_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    course = db.get(Course, quiz.course_id)
    if not course or course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    return (
        db.query(QuizSubmission)
        .filter(QuizSubmission.quiz_id == quiz_id)
        .order_by(QuizSubmission.id.asc())
        .all()
    )