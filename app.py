import os
from functools import wraps
from io import StringIO
import csv
from flask import Flask, render_template, redirect, url_for, flash, request, Response, abort
from flask_login import current_user, login_user, logout_user, login_required
from sqlalchemy import func
from config import Config
from extensions import db, login_manager
from models import User, Student, Supervisor, Direction, Application
from recommender import recommend

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)

    def role_required(*roles):
        def decorator(fn):
            @wraps(fn)
            @login_required
            def wrapped(*args, **kwargs):
                if current_user.role not in roles:
                    abort(403)
                return fn(*args, **kwargs)
            return wrapped
        return decorator

    @app.context_processor
    def inject_globals():
        return {"Direction": Direction}

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            role = request.form.get("role", "student")
            if role not in ("student", "supervisor") or not name or "@" not in email or len(password) < 6:
                flash("Проверьте данные. Пароль должен содержать минимум 6 символов.", "danger")
            elif User.query.filter_by(email=email).first():
                flash("Пользователь с такой почтой уже существует.", "danger")
            else:
                user = User(full_name=name, email=email, role=role)
                user.set_password(password)
                db.session.add(user)
                db.session.flush()
                if role == "student":
                    profile = Student(user_id=user.id, program="Прикладная информатика")
                else:
                    profile = Supervisor(user_id=user.id, department="Кафедра прикладной информатики")
                db.session.add(profile)
                db.session.commit()
                login_user(user)
                flash("Аккаунт создан. Заполните профиль.", "success")
                return redirect(url_for("student_dashboard" if role == "student" else "supervisor_dashboard"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            user = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
            if user and user.check_password(request.form.get("password", "")):
                login_user(user)
                return redirect(url_for("dashboard"))
            flash("Неверная почта или пароль.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("index"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        if current_user.role == "student": return redirect(url_for("student_dashboard"))
        if current_user.role == "supervisor": return redirect(url_for("supervisor_dashboard"))
        return redirect(url_for("admin_dashboard"))

    @app.route("/student", methods=["GET", "POST"])
    @role_required("student")
    def student_dashboard():
        student = current_user.student
        if request.method == "POST":
            student.program = request.form.get("program", "").strip()[:160]
            student.course = max(1, min(6, int(request.form.get("course", 1))))
            student.work_type = request.form.get("work_type", "Курсовая")
            student.topic = request.form.get("topic", "").strip()[:300]
            student.keywords = request.form.get("keywords", "").strip()[:500]
            student.preferred_format = request.form.get("preferred_format", "Гибрид")
            ids = [int(x) for x in request.form.getlist("interests") if x.isdigit()]
            student.interests = Direction.query.filter(Direction.id.in_(ids)).all()
            db.session.commit()
            flash("Анкета сохранена.", "success")
        recs = recommend(student, Supervisor.query.all())
        return render_template("student.html", student=student, directions=Direction.query.order_by(Direction.name).all(),
                               recommendations=recs, applications=Application.query.filter_by(student_id=student.id).order_by(Application.created_at.desc()).all())

    @app.route("/supervisor", methods=["GET", "POST"])
    @role_required("supervisor")
    def supervisor_dashboard():
        sup = current_user.supervisor
        if request.method == "POST":
            sup.degree = request.form.get("degree", "")[:120]
            sup.position = request.form.get("position", "")[:120]
            sup.department = request.form.get("department", "")[:160]
            sup.bio = request.form.get("bio", "")[:2000]
            sup.keywords = request.form.get("keywords", "")[:1000]
            sup.publications = request.form.get("publications", "")[:3000]
            sup.max_students = max(0, min(100, int(request.form.get("max_students", 0))))
            sup.available = request.form.get("available") == "on"
            sup.work_types = ",".join(request.form.getlist("work_types"))
            sup.formats = ",".join(request.form.getlist("formats"))
            ids = [int(x) for x in request.form.getlist("research_areas") if x.isdigit()]
            sup.research_areas = Direction.query.filter(Direction.id.in_(ids)).all()
            db.session.commit()
            flash("Научный профиль обновлён.", "success")
        applications = Application.query.filter_by(supervisor_id=sup.id).order_by(Application.created_at.desc()).all()
        return render_template("supervisor.html", supervisor=sup, directions=Direction.query.order_by(Direction.name).all(), applications=applications)

    @app.route("/application/<int:application_id>/<action>", methods=["POST"])
    @role_required("supervisor")
    def application_action(application_id, action):
        application = db.session.get(Application, application_id) or abort(404)
        if application.supervisor_id != current_user.supervisor.id: abort(403)
        if action not in ("accept", "reject"): abort(400)
        if application.status != "Новая":
            flash("Эта заявка уже обработана.", "warning")
        elif action == "accept":
            sup = current_user.supervisor
            if not sup.available or sup.free_slots <= 0:
                flash("Нет свободных мест для принятия заявки.", "danger")
            else:
                application.status = "Принята"
                sup.current_students += 1
                db.session.commit()
                flash("Заявка принята.", "success")
        else:
            application.status = "Отклонена"
            db.session.commit()
            flash("Заявка отклонена.", "info")
        return redirect(url_for("supervisor_dashboard"))

    @app.route("/apply/<int:supervisor_id>", methods=["POST"])
    @role_required("student")
    def apply(supervisor_id):
        sup = db.session.get(Supervisor, supervisor_id) or abort(404)
        student = current_user.student
        if not student.topic.strip():
            flash("Сначала укажите тему работы в анкете.", "warning")
        elif not sup.available or sup.free_slots <= 0:
            flash("У выбранного преподавателя нет свободных мест.", "danger")
        elif Application.query.filter_by(student_id=student.id, supervisor_id=sup.id, status="Новая").first():
            flash("У вас уже есть необработанная заявка этому преподавателю.", "warning")
        else:
            score = next((x["score"] for x in recommend(student, [sup])), 0)
            db.session.add(Application(student_id=student.id, supervisor_id=sup.id, topic=student.topic, match_score=score))
            db.session.commit()
            flash("Заявка отправлена преподавателю.", "success")
        return redirect(url_for("student_dashboard"))

    @app.route("/supervisor/<int:supervisor_id>")
    @login_required
    def supervisor_profile(supervisor_id):
        sup = db.session.get(Supervisor, supervisor_id) or abort(404)
        return render_template("profile.html", supervisor=sup)

    @app.route("/admin")
    @role_required("admin")
    def admin_dashboard():
        supervisors = Supervisor.query.join(User).order_by(User.full_name).all()
        return render_template("admin.html", users=User.query.order_by(User.role, User.full_name).all(),
                               supervisors=supervisors, directions=Direction.query.order_by(Direction.name).all(),
                               applications=Application.query.count(), students=Student.query.count())

    @app.route("/admin/user/<int:user_id>/delete", methods=["POST"])
    @role_required("admin")
    def delete_user(user_id):
        user = db.session.get(User, user_id) or abort(404)
        if user.id == current_user.id:
            flash("Нельзя удалить собственную учётную запись.", "warning")
        else:
            db.session.delete(user)
            db.session.commit()
            flash("Пользователь удалён.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/direction", methods=["POST"])
    @role_required("admin")
    def add_direction():
        name = request.form.get("name", "").strip()
        if name and not Direction.query.filter_by(name=name).first():
            db.session.add(Direction(name=name, description=request.form.get("description", "")))
            db.session.commit()
            flash("Направление добавлено.", "success")
        else:
            flash("Укажите уникальное название направления.", "danger")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/export.csv")
    @role_required("admin")
    def export_csv():
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["Руководитель", "Кафедра", "Студентов", "Максимум", "Свободно", "Доступен"])
        for s in Supervisor.query.join(User).order_by(User.full_name).all():
            writer.writerow([s.user.full_name, s.department, s.current_students, s.max_students, s.free_slots, "Да" if s.available else "Нет"])
        return Response("\ufeff" + output.getvalue(), mimetype="text/csv; charset=utf-8",
                        headers={"Content-Disposition": "attachment; filename=supervisor_load.csv"})

    @app.errorhandler(403)
    def forbidden(_): return render_template("error.html", code=403, message="Недостаточно прав для просмотра этой страницы."), 403
    @app.errorhandler(404)
    def not_found(_): return render_template("error.html", code=404, message="Запрашиваемая страница не найдена."), 404

    with app.app_context():
        db.create_all()
    return app

app = create_app()
if __name__ == "__main__":
    app.run(debug=True)
