from app import create_app
from extensions import db
from models import User, Student, Supervisor, Direction, Application

app = create_app()
with app.app_context():
    db.drop_all()
    db.create_all()
    names = [
        "Машинное обучение и анализ данных", "Веб-разработка",
        "Информационная безопасность", "Проектирование информационных систем",
        "Робототехника", "Цифровая экономика",
        "Образовательные технологии", "Геоинформационные системы"
    ]
    directions = [Direction(name=n, description="Научное направление кафедры") for n in names]
    db.session.add_all(directions)
    db.session.flush()

    supervisors_data = [
        ("Анна Смирнова", "Кандидат технических наук", [0, 5, 6], "машинное обучение анализ данных Python образовательная аналитика прогнозирование"),
        ("Иван Петров", "Доктор технических наук", [1, 3], "Flask Python API базы данных веб приложения"),
        ("Мария Волкова", "Кандидат физико-математических наук", [2], "кибербезопасность сети криптография защита информации"),
        ("Дмитрий Соколов", "Кандидат технических наук", [3, 1], "архитектура систем UML проектирование информационные системы"),
        ("Елена Кузнецова", "Кандидат технических наук", [4], "робототехника Arduino датчики компьютерное зрение"),
        ("Алексей Морозов", "Доцент", [5, 0], "цифровая экономика большие данные аналитика бизнес"),
        ("Ольга Новикова", "Кандидат педагогических наук", [6, 0], "электронное обучение LMS образовательная аналитика Python"),
        ("Сергей Орлов", "Доцент", [7, 3], "GIS геоинформационные системы пространственный анализ картография"),
        ("Наталья Белова", "Кандидат технических наук", [0, 2], "нейронные сети анализ данных безопасность"),
        ("Павел Фёдоров", "Доцент", [1, 4], "JavaScript интерфейсы робототехника мобильная разработка"),
    ]
    supervisors = []
    for i, (name, degree, ids, keywords) in enumerate(supervisors_data, 1):
        user = User(full_name=name, email=f"supervisor{i}@demo.ru", role="supervisor")
        user.set_password("demo123")
        db.session.add(user)
        db.session.flush()
        sup = Supervisor(user_id=user.id, degree=degree, position="Доцент" if i % 2 else "Профессор",
                         department="Кафедра прикладной информатики", keywords=keywords,
                         publications=f"Исследования и публикации по теме: {keywords}.",
                         max_students=4 + i % 3, current_students=(i % 3),
                         available=(i not in [3, 8]),
                         work_types="Курсовая,ВКР,Магистерская,Научный проект")
        sup.research_areas = [directions[j] for j in ids]
        db.session.add(sup)
        supervisors.append(sup)

    topics = [
        "Применение машинного обучения для анализа успеваемости студентов",
        "Разработка веб-сервиса для кафедры", "Защита персональных данных в вузе",
        "Проектирование информационной системы библиотеки", "Роботизированная платформа",
        "Цифровая трансформация малого бизнеса", "Адаптивная система электронного обучения",
        "Геоинформационный анализ городской среды", "Прогнозирование спроса методами ML",
        "Разработка REST API на Python", "Анализ сетевых угроз", "Моделирование бизнес-процессов",
        "Система компьютерного зрения для робота", "Аналитика цифровых рынков",
        "Оценка эффективности онлайн-курсов", "Картографирование инфраструктуры",
        "Классификация текстов нейронными сетями", "Веб-приложение для учёта заявок",
        "Аутентификация пользователей информационной системы", "Интеллектуальная система рекомендаций",
        "Анализ данных образовательной платформы", "Разработка интерфейса личного кабинета",
        "Обнаружение аномалий в сетевом трафике", "Интеграция информационных систем",
        "Автоматизация лабораторного стенда", "Модель цифровой зрелости организации",
        "Чат-бот для поддержки студентов", "Пространственный анализ транспортной доступности",
        "Оценка качества образовательных данных", "Сервис визуализации научных результатов"
    ]
    students = []
    for i in range(20):
        user = User(full_name=f"Студент Демонстрационный {i+1}", email=f"student{i+1}@demo.ru", role="student")
        user.set_password("demo123")
        db.session.add(user)
        db.session.flush()
        student = Student(user_id=user.id, program="Прикладная информатика", course=1 + i % 4,
                          work_type=["Курсовая", "ВКР", "Магистерская", "Научный проект"][i % 4],
                          topic=topics[i], keywords="Python, анализ данных" if i % 2 == 0 else "информационные системы",
                          preferred_format=["Очно", "Онлайн", "Гибрид"][i % 3])
        student.interests = [directions[i % 8], directions[(i + 1) % 8]]
        db.session.add(student)
        students.append(student)

    db.session.flush()
    for i in range(20):
        db.session.add(Application(
            student_id=students[i].id,
            supervisor_id=supervisors[i % 10].id,
            topic=topics[i],
            match_score=round(55 + (i * 7) % 43, 1),
            status=["Новая", "Принята", "Отклонена", "Новая"][i % 4]
        ))
    admin = User(full_name="Администратор", email="admin@demo.ru", role="admin")
    admin.set_password("admin123")
    db.session.add(admin)
    db.session.commit()
    print("Демо-данные созданы.")
    print("admin@demo.ru / admin123")
    print("student1@demo.ru / demo123")
    print("supervisor1@demo.ru / demo123")
