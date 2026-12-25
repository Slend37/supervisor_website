from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager

student_interests = db.Table(
    "student_interests",
    db.Column("student_id", db.Integer, db.ForeignKey("students.id"), primary_key=True),
    db.Column("direction_id", db.Integer, db.ForeignKey("directions.id"), primary_key=True),
)
supervisor_interests = db.Table(
    "supervisor_interests",
    db.Column("supervisor_id", db.Integer, db.ForeignKey("supervisors.id"), primary_key=True),
    db.Column("direction_id", db.Integer, db.ForeignKey("directions.id"), primary_key=True),
)

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # student, supervisor, admin
    student = db.relationship("Student", back_populates="user", uselist=False)
    supervisor = db.relationship("Supervisor", back_populates="user", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

class Direction(db.Model):
    __tablename__ = "directions"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.Text, default="")
    students = db.relationship("Student", secondary=student_interests, back_populates="interests")
    supervisors = db.relationship("Supervisor", secondary=supervisor_interests, back_populates="research_areas")

class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    program = db.Column(db.String(160), nullable=False)
    course = db.Column(db.Integer, nullable=False, default=1)
    work_type = db.Column(db.String(40), nullable=False, default="Курсовая")
    topic = db.Column(db.String(300), default="")
    keywords = db.Column(db.Text, default="")
    preferred_format = db.Column(db.String(30), default="Гибрид")
    user = db.relationship("User", back_populates="student")
    interests = db.relationship("Direction", secondary=student_interests, back_populates="students")
    requests = db.relationship("Application", back_populates="student", cascade="all, delete-orphan")

class Supervisor(db.Model):
    __tablename__ = "supervisors"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    degree = db.Column(db.String(120), default="")
    position = db.Column(db.String(120), default="Доцент")
    department = db.Column(db.String(160), default="Кафедра прикладной информатики")
    bio = db.Column(db.Text, default="")
    keywords = db.Column(db.Text, default="")
    publications = db.Column(db.Text, default="")
    max_students = db.Column(db.Integer, default=5)
    current_students = db.Column(db.Integer, default=0)
    available = db.Column(db.Boolean, default=True)
    work_types = db.Column(db.String(300), default="Курсовая,ВКР,Магистерская,Научный проект")
    formats = db.Column(db.String(100), default="Очно,Онлайн,Гибрид")
    user = db.relationship("User", back_populates="supervisor")
    research_areas = db.relationship("Direction", secondary=supervisor_interests, back_populates="supervisors")
    applications = db.relationship("Application", back_populates="supervisor")

    @property
    def free_slots(self):
        return max(0, self.max_students - self.current_students)

class Application(db.Model):
    __tablename__ = "applications"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    supervisor_id = db.Column(db.Integer, db.ForeignKey("supervisors.id"), nullable=False)
    topic = db.Column(db.String(300), nullable=False)
    match_score = db.Column(db.Float, nullable=False, default=0)
    status = db.Column(db.String(30), nullable=False, default="Новая")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    student = db.relationship("Student", back_populates="requests")
    supervisor = db.relationship("Supervisor", back_populates="applications")
