import re

STOP_WORDS = {"и", "в", "на", "для", "по", "с", "при", "из", "к"}

def tokens(text):
    words = re.findall(r"[а-яёa-z0-9+#.-]+", (text or "").lower())
    return {w.strip(".-") for w in words if len(w) > 1 and w not in STOP_WORDS}

def recommend(student, supervisors):
    student_directions = {d.id for d in student.interests}
    student_terms = tokens(" ".join([student.topic or "", student.keywords or ""]))
    results = []
    for supervisor in supervisors:
        sup_directions = {d.id for d in supervisor.research_areas}
        direction_score = (
            len(student_directions & sup_directions) / len(student_directions)
            if student_directions else 0
        )
        sup_terms = tokens(" ".join([
            supervisor.keywords or "", supervisor.bio or "",
            " ".join(d.name for d in supervisor.research_areas)
        ]))
        keyword_score = len(student_terms & sup_terms) / len(student_terms) if student_terms else 0
        supported_types = {x.strip() for x in (supervisor.work_types or "").split(",")}
        type_score = 1.0 if student.work_type in supported_types else 0.0
        availability_score = 1.0 if supervisor.available and supervisor.free_slots > 0 else 0.0
        total = 100 * (
            0.35 * direction_score +
            0.35 * keyword_score +
            0.15 * type_score +
            0.15 * availability_score
        )
        results.append({
            "supervisor": supervisor,
            "score": round(total, 1),
            "direction_score": round(direction_score * 100),
            "keyword_score": round(keyword_score * 100),
            "type_score": round(type_score * 100),
            "availability_score": round(availability_score * 100),
        })
    return sorted(results, key=lambda x: (x["score"], x["supervisor"].free_slots), reverse=True)
