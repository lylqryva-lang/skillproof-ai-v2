"""
SkillProof AI — təqdimat üçün təmiz demo baza.

İstifadə:
    python seed_demo.py            # skillproof.db mövcuddursa, ehtiyat nüsxəsini saxlayıb yenisini yaradır
    python seed_demo.py --path demo.db

Bütün şəxslər, şirkət və CV-lər UYDURMADIR. E-maillər @example.com
domenindədir, ona görə heç bir real şəxsə məktub getmir.

Hər hesab üçün ayrıca təsadüfi şifrə yaradılır və yalnız
demo_logins.txt faylına yazılır (bu fayl GitHub-a yüklənmir).
"""

import argparse
import json
import os
import secrets
import shutil
import sqlite3
import time
from datetime import datetime, timedelta, timezone

import bcrypt

LOGINS_FILE = "demo_logins.txt"


def new_password():
    """Hər hesab üçün ayrıca, güclü təsadüfi şifrə."""
    return secrets.token_urlsafe(9)


def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


# =====================================================
# PDF CV yaratmaq
# =====================================================

def _find_font():
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def make_cv_pdf(path, cv):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    font_path = _find_font()
    font = "Helvetica"

    if font_path:
        pdfmetrics.registerFont(TTFont("CVFont", font_path))
        font = "CVFont"

    def txt(value):
        if font == "Helvetica":
            return (
                value.replace("ə", "e").replace("Ə", "E")
                .replace("ı", "i").replace("İ", "I")
                .replace("ğ", "g").replace("ş", "s").replace("Ş", "S")
                .replace("ç", "c").replace("Ç", "C")
                .replace("ö", "o").replace("ü", "u").replace("Ü", "U")
            )
        return value

    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4
    y = height - 60

    c.setFillColorRGB(0.31, 0.27, 0.9)
    c.rect(0, height - 110, width, 110, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont(font, 22)
    c.drawString(50, height - 60, txt(cv["name"]))
    c.setFont(font, 12)
    c.drawString(50, height - 82, txt(cv["title"]))
    c.drawString(50, height - 98, txt(f"{cv['email']}  ·  Bakı, Azərbaycan"))

    c.setFillColorRGB(0.06, 0.09, 0.16)
    y = height - 145

    def section(title):
        nonlocal y
        y -= 8
        c.setFont(font, 13)
        c.setFillColorRGB(0.31, 0.27, 0.9)
        c.drawString(50, y, txt(title.replace("i", "İ").upper()))
        c.setFillColorRGB(0.06, 0.09, 0.16)
        y -= 20

    def line(value, size=10.5, indent=0):
        nonlocal y
        c.setFont(font, size)
        words = txt(value).split()
        current = ""
        for word in words:
            trial = (current + " " + word).strip()
            if c.stringWidth(trial, font, size) > width - 100 - indent:
                c.drawString(50 + indent, y, current)
                y -= 15
                current = word
            else:
                current = trial
        if current:
            c.drawString(50 + indent, y, current)
            y -= 15

    section("Haqqımda")
    line(cv["about"])

    section("Təhsil")
    for item in cv["education"]:
        line("• " + item)

    section("Təcrübə")
    for item in cv["experience"]:
        line("• " + item)

    section("Layihələr")
    for item in cv["projects"]:
        line("• " + item)

    section("Bacarıqlar")
    line(", ".join(cv["skills"]))

    section("Dillər")
    line(cv["languages"])

    c.setFont(font, 8)
    c.setFillColorRGB(0.5, 0.5, 0.5)
    c.drawString(50, 30, txt("Bu CV SkillProof AI təqdimatı üçün yaradılmış uydurma nümunədir."))
    c.save()


# =====================================================
# Demo məzmunu
# =====================================================

DATA_QUESTIONS = [
    ("SQL-də qruplaşdırılmış nəticələri aqreqat funksiyaya görə süzmək üçün hansı ifadədən istifadə olunur?",
     {"A": "WHERE", "B": "HAVING", "C": "ORDER BY", "D": "LIMIT"}, "B",
     "HAVING GROUP BY-dan sonra aqreqat nəticələri süzür; WHERE isə qruplaşdırmadan əvvəl işləyir.", "SQL"),
    ("Pandas-da iki DataFrame-i ortaq sütun üzrə birləşdirmək üçün ən uyğun funksiya hansıdır?",
     {"A": "pd.concat()", "B": "pd.merge()", "C": "df.append()", "D": "df.stack()"}, "B",
     "pd.merge() SQL JOIN məntiqi ilə açar sütun üzrə birləşdirir.", "Python"),
    ("Paylanmada kənar (outlier) qiymətlər olduqda mərkəzi meyli hansı göstərici daha dayanıqlı ifadə edir?",
     {"A": "Orta qiymət", "B": "Median", "C": "Dispersiya", "D": "Maksimum"}, "B",
     "Median kənar qiymətlərdən az təsirlənir.", "Statistika"),
    ("Excel-də başqa cədvəldən açar dəyərə görə məlumat gətirmək üçün müasir və çevik funksiya hansıdır?",
     {"A": "XLOOKUP", "B": "CONCAT", "C": "COUNTIF", "D": "ROUND"}, "A",
     "XLOOKUP həm sola, həm sağa axtarış edə bilir və VLOOKUP-dan çevikdir.", "Excel"),
    ("Power BI-da ölçülər (measures) hansı dildə yazılır?",
     {"A": "M", "B": "DAX", "C": "Python", "D": "VBA"}, "B",
     "Measure-lər DAX ilə yazılır; M isə Power Query-də məlumat hazırlığı üçündür.", "Power BI"),
    ("İki dəyişən arasında korrelyasiya əmsalı -0.85 çıxıb. Bu nə deməkdir?",
     {"A": "Əlaqə yoxdur", "B": "Güclü müsbət əlaqə", "C": "Güclü mənfi əlaqə", "D": "Biri digərinə səbəb olur"}, "C",
     "-0.85 güclü tərs əlaqədir; korrelyasiya səbəbiyyət demək deyil.", "Statistika"),
    ("SQL-də sol cədvəlin bütün sətirlərini və sağ cədvəldən uyğun gələnləri qaytaran JOIN hansıdır?",
     {"A": "INNER JOIN", "B": "LEFT JOIN", "C": "CROSS JOIN", "D": "SELF JOIN"}, "B",
     "LEFT JOIN sol cədvəlin bütün sətirlərini saxlayır.", "SQL"),
    ("Pandas-da boş (NaN) dəyərləri sütunun mediani ilə doldurmaq üçün hansı yazılış düzgündür?",
     {"A": "df['x'].dropna()", "B": "df['x'].fillna(df['x'].median())", "C": "df['x'].replace(0)", "D": "df['x'].isna()"}, "B",
     "fillna() boşluqları verilən dəyərlə doldurur.", "Python"),
    ("Aylara görə satış dinamikasını göstərmək üçün ən uyğun qrafik növü hansıdır?",
     {"A": "Dairəvi (pie) qrafik", "B": "Xətti (line) qrafik", "C": "Səpələnmə (scatter)", "D": "Histoqram"}, "B",
     "Zamana görə dəyişim xətti qrafiklə ən aydın görünür.", "Data Visualization"),
    ("A/B testində p-dəyəri 0.03 alınıb (α = 0.05). Hansı nəticə düzgündür?",
     {"A": "Fərq statistik əhəmiyyətlidir", "B": "Fərq yoxdur", "C": "Test yanlışdır", "D": "Nümunə çox böyükdür"}, "A",
     "p < α olduğu üçün sıfır fərziyyə rədd edilir.", "Statistika"),
]

JAVA_QUESTIONS = [
    ("Java-da HashMap və TreeMap arasındakı əsas fərq nədir?",
     {"A": "TreeMap açarları sıralı saxlayır", "B": "HashMap thread-safe-dir", "C": "TreeMap null açar qəbul edir", "D": "Fərq yoxdur"}, "A",
     "TreeMap qırmızı-qara ağac əsasındadır və açarları sıralı saxlayır.", "Java"),
    ("Spring Boot-da REST endpoint yaratmaq üçün sinif üzərində hansı annotasiya istifadə olunur?",
     {"A": "@Entity", "B": "@RestController", "C": "@Repository", "D": "@Bean"}, "B",
     "@RestController cavabı birbaşa JSON kimi qaytarır.", "Spring Boot"),
    ("HTTP-də yeni resurs yaratmaq üçün adətən hansı metod işlədilir?",
     {"A": "GET", "B": "DELETE", "C": "POST", "D": "HEAD"}, "C",
     "POST yeni resurs yaratmaq üçündür.", "REST API"),
    ("SQL-də eyni sorğunun təkrar-təkrar sürətli işləməsi üçün sütuna nə əlavə olunur?",
     {"A": "Trigger", "B": "Index", "C": "View", "D": "Sequence"}, "B",
     "Index axtarışı sürətləndirir.", "SQL"),
    ("Java-da 'final' açar sözü dəyişənə tətbiq olunduqda nə edir?",
     {"A": "Dəyişəni statik edir", "B": "Dəyəri yenidən təyin etməyə icazə vermir", "C": "Dəyişəni silir", "D": "Thread-safe edir"}, "B",
     "final dəyişənə yalnız bir dəfə dəyər verilə bilər.", "Java"),
    ("Git-də başqa branch-dakı dəyişiklikləri cari branch-a birləşdirmək üçün hansı əmr istifadə olunur?",
     {"A": "git clone", "B": "git merge", "C": "git init", "D": "git status"}, "B",
     "git merge branch-ları birləşdirir.", "Git"),
    ("JPA-da entity-lər arasında 'bir-çox' əlaqə hansı annotasiya ilə qurulur?",
     {"A": "@OneToMany", "B": "@Id", "C": "@Column", "D": "@Transient"}, "A",
     "@OneToMany bir entity-nin çox entity ilə əlaqəsini təsvir edir.", "Spring Boot"),
    ("Java-da yoxlanılan (checked) istisnaya nümunə hansıdır?",
     {"A": "NullPointerException", "B": "IOException", "C": "ArithmeticException", "D": "ClassCastException"}, "B",
     "IOException compile zamanı tutulmalı və ya elan edilməlidir.", "Java"),
    ("REST API-də resurs tapılmadıqda qaytarılan standart HTTP status kodu hansıdır?",
     {"A": "200", "B": "201", "C": "404", "D": "500"}, "C",
     "404 Not Found resursun mövcud olmadığını bildirir.", "REST API"),
    ("Java-da interfeys və abstrakt sinif haqqında hansı fikir düzgündür?",
     {"A": "Sinif bir neçə interfeysi implement edə bilər", "B": "Abstrakt sinifin konstruktoru ola bilməz",
      "C": "İnterfeysdə heç bir metodun gövdəsi ola bilməz", "D": "Sinif bir neçə abstrakt sinfi extend edə bilər"}, "A",
     "Java-da çoxlu irsiyyət yalnız interfeyslər vasitəsilə mümkündür.", "Java"),
]


def split_questions(raw):
    questions, key = [], []
    for text, options, correct, explanation, skill in raw:
        questions.append({"question": text, "options": options, "skill": skill})
        key.append({"correct_answer": correct, "explanation": explanation, "skill": skill})
    return questions, key


def evaluation_for(raw, correct_indexes, integrity):
    details = []
    for index, (_, _, correct, explanation, skill) in enumerate(raw):
        ok = index in correct_indexes
        selected = correct if ok else ("A" if correct != "A" else "C")
        details.append({
            "question_number": index + 1, "skill": skill,
            "selected_answer": selected, "correct_answer": correct,
            "is_correct": ok, "explanation": explanation
        })
    correct_count = len(correct_indexes)
    score = correct_count * 10
    final = round(score * integrity / 100)
    return score, final, {
        "correct": correct_count, "total": 10, "min_correct": 7,
        "raw_score": score, "integrity": integrity, "final_score": final,
        "passed": final >= 70 and integrity >= 50, "details": details
    }


def proctor(events, monitor="ok"):
    base = {"look_away": 0, "talking": 0, "no_face": 0, "multi_face": 0, "copy_paste": 0}
    base.update(events)
    return {"camera": "ok", "monitor": monitor, "events": base, "snapshots": [], "violation": None}


CANDIDATES = [
    {
        "key": "nigar", "name": "Nigar Əliyeva", "email": "nigar@example.com", "vacancy": "data",
        "title": "Junior Data Analyst",
        "about": "Statistika və İqtisadiyyat ixtisası üzrə məzun. Məlumatların təmizlənməsi, SQL sorğuları və Power BI hesabatları ilə 1 il təcrübə.",
        "education": ["UNEC — Statistika (bakalavr), 2021–2025, ÜOMG 88/100"],
        "experience": ["Analitika təcrübəçisi, pərakəndə şirkət (2024–2025): satış hesabatlarının Power BI-da avtomatlaşdırılması",
                       "SQL ilə həftəlik KPI sorğularının hazırlanması"],
        "projects": ["Satış proqnozu: Python (pandas, scikit-learn) ilə aylıq satış proqnozu",
                     "Power BI: regionlar üzrə interaktiv satış paneli"],
        "skills": ["Python", "SQL", "Excel", "Power BI", "Statistika", "Data Visualization"],
        "languages": "Azərbaycan (ana dili), İngilis (B2), Rus (B1)",
        "analysis": {"score": 88,
                     "summary": "Namizədin CV-si vakansiyanın əsas tələbləri ilə güclü uyğunluq göstərir: SQL, Python və Power BI üzrə real layihə və təcrübə qeyd olunub.",
                     "detected_skills": ["Python", "SQL", "Excel", "Power BI", "Statistika", "Data Visualization"],
                     "matched_skills": ["Python", "SQL", "Excel", "Power BI", "Statistika"],
                     "missing_skills": [],
                     "strengths": ["Power BI üzrə praktiki təcrübə", "SQL ilə KPI hesabatları", "Statistika təhsili"],
                     "recommendations": ["A/B test təcrübəsini nümayiş etdirən layihə əlavə etmək"]},
        "test": {"status": "Tamamlandı", "correct": [0, 1, 2, 3, 4, 5, 6, 7, 9], "events": {"look_away": 1, "talking": 1}},
    },
    {
        "key": "murad", "name": "Murad Həsənov", "email": "murad@example.com", "vacancy": "data",
        "title": "Data Analytics tələbəsi",
        "about": "İnformasiya texnologiyaları tələbəsi. Excel və SQL ilə məlumat təhlili, Python-da pandas ilə ilkin təcrübə.",
        "education": ["ADNSU — İnformasiya texnologiyaları (bakalavr), 2023–2027"],
        "experience": ["Könüllü məlumat təhlilçisi, tələbə təşkilatı (2025): tədbir iştirakçılarının sorğu nəticələrinin təhlili"],
        "projects": ["Excel: büdcə izləmə cədvəli və pivot hesabatlar", "SQL: kitabxana bazası üzrə sorğular"],
        "skills": ["Excel", "SQL", "Python (əsas)", "Statistika (əsas)"],
        "languages": "Azərbaycan (ana dili), İngilis (B1)",
        "analysis": {"score": 76,
                     "summary": "Namizəd SQL və Excel üzrə əsas biliklərə malikdir, Python və statistika əsas səviyyədədir. Power BI təcrübəsi CV-də göstərilməyib.",
                     "detected_skills": ["Excel", "SQL", "Python", "Statistika"],
                     "matched_skills": ["Excel", "SQL", "Python", "Statistika"],
                     "missing_skills": ["Power BI"],
                     "strengths": ["SQL sorğuları üzrə layihə", "Excel pivot hesabatları"],
                     "recommendations": ["Power BI üzrə kiçik panel layihəsi hazırlamaq"]},
        "test": {"status": "Göndərilib"},
    },
    {
        "key": "aysu", "name": "Aysu Kərimova", "email": "aysu@example.com", "vacancy": "data",
        "title": "Junior Analyst",
        "about": "Riyaziyyat ixtisası üzrə məzun, məlumat analitikası kursunu bitirib.",
        "education": ["BDU — Tətbiqi riyaziyyat (bakalavr), 2020–2024"],
        "experience": ["Riyaziyyat müəllimi (2024–2025)"],
        "projects": ["Kurs layihəsi: Excel və Power BI ilə satış təhlili"],
        "skills": ["Excel", "Power BI", "Statistika", "SQL (əsas)"],
        "languages": "Azərbaycan (ana dili), İngilis (B2), Türk (C1)",
        "analysis": {"score": 71,
                     "summary": "Statistika və Power BI üzrə kurs səviyyəsində bilik var, Python təcrübəsi qeyd olunmayıb.",
                     "detected_skills": ["Excel", "Power BI", "Statistika", "SQL"],
                     "matched_skills": ["Excel", "Power BI", "Statistika", "SQL"],
                     "missing_skills": ["Python"],
                     "strengths": ["Güclü riyazi baza"],
                     "recommendations": ["Python və pandas üzrə praktiki layihə"]},
        "test": {"status": "Kənarlaşdırılıb", "reason": "Test zamanı başqa vərəqə/pəncərəyə keçid edildi.",
                 "events": {"look_away": 2}},
    },
    {
        "key": "elvin", "name": "Elvin Quliyev", "email": "elvin@example.com", "vacancy": "data",
        "title": "Satış nümayəndəsi",
        "about": "Satış və müştəri xidməti sahəsində 3 il təcrübə. Analitikaya keçid etmək istəyir.",
        "education": ["ADİU — Marketinq (bakalavr), 2017–2021"],
        "experience": ["Satış nümayəndəsi (2021–2025)"],
        "projects": ["Excel ilə aylıq satış cədvəlləri"],
        "skills": ["Excel", "Ünsiyyət", "Satış"],
        "languages": "Azərbaycan (ana dili), Rus (B2)",
        "analysis": {"score": 42,
                     "summary": "CV-də vakansiyanın texniki tələblərindən yalnız Excel qeyd olunub; SQL, Python və Power BI təcrübəsi yoxdur.",
                     "detected_skills": ["Excel"], "matched_skills": ["Excel"],
                     "missing_skills": ["Python", "SQL", "Power BI", "Statistika"],
                     "strengths": ["Müştəri və satış təcrübəsi"],
                     "recommendations": ["SQL və Power BI üzrə əsas kurs keçmək"]},
        "test": None,
    },
    {
        "key": "kamran", "name": "Kamran Babayev", "email": "kamran@example.com", "vacancy": "java",
        "title": "Java Developer",
        "about": "Java və Spring Boot ilə 1 il kommersiya təcrübəsi olan backend developer.",
        "education": ["ADA Universiteti — Kompüter elmləri (bakalavr), 2020–2024"],
        "experience": ["Junior Java developer, fintex startap (2024–2025): REST API-lərin hazırlanması"],
        "projects": ["Onlayn sifariş sistemi: Spring Boot, PostgreSQL, Docker"],
        "skills": ["Java", "Spring Boot", "SQL", "REST API", "Git", "Docker"],
        "languages": "Azərbaycan (ana dili), İngilis (C1)",
        "analysis": {"score": 83,
                     "summary": "Spring Boot və REST API üzrə kommersiya təcrübəsi vakansiyaya yüksək uyğunluq göstərir.",
                     "detected_skills": ["Java", "Spring Boot", "SQL", "REST API", "Git", "Docker"],
                     "matched_skills": ["Java", "Spring Boot", "SQL", "REST API", "Git"],
                     "missing_skills": [],
                     "strengths": ["Real layihədə REST API təcrübəsi", "Docker bilikləri"],
                     "recommendations": ["Test yazma (JUnit) təcrübəsini qeyd etmək"]},
        "test": {"status": "Tamamlandı", "correct": [0, 1, 2, 3, 4, 5, 6, 8],
                 "events": {"look_away": 3, "talking": 2, "no_face": 1}},
    },
    {
        "key": "leyla", "name": "Leyla Nəsirova", "email": "leyla@example.com", "vacancy": "java",
        "title": "Backend Developer",
        "about": "Java backend developer, mikroservis arxitekturası və SQL optimizasiyası ilə maraqlanır.",
        "education": ["BMU — Kompüter mühəndisliyi (bakalavr), 2019–2023"],
        "experience": ["Backend developer, e-ticarət şirkəti (2023–2025)"],
        "projects": ["Ödəniş xidməti üçün Spring Boot mikroservisi", "SQL sorğularının indekslərlə optimizasiyası"],
        "skills": ["Java", "Spring Boot", "SQL", "REST API", "Git", "JPA"],
        "languages": "Azərbaycan (ana dili), İngilis (B2)",
        "analysis": {"score": 91,
                     "summary": "Vakansiyanın bütün əsas tələbləri CV-də real təcrübə ilə təsdiqlənir.",
                     "detected_skills": ["Java", "Spring Boot", "SQL", "REST API", "Git", "JPA"],
                     "matched_skills": ["Java", "Spring Boot", "SQL", "REST API", "Git"],
                     "missing_skills": [],
                     "strengths": ["2 illik backend təcrübəsi", "SQL optimizasiyası"],
                     "recommendations": []},
        "test": {"status": "Tamamlandı", "correct": [0, 1, 2, 3, 4, 5, 6, 7, 8], "events": {},
                 "invited": True},
    },
]


def seed(db_path):
    from database import create_tables

    os.environ["DB_PATH"] = db_path
    create_tables()

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")

    _ensure_extra_schema(conn)

    logins = []

    company_code = "SP-" + secrets.token_hex(3).upper()

    company_id = conn.execute(
        "INSERT INTO companies (name, code) VALUES (?, ?)",
        ("Nova Tech MMC", company_code)
    ).lastrowid

    hr_password = new_password()
    logins.append(("HR (Nova Tech MMC)", "hr@example.com", hr_password))

    hr_id = conn.execute("""
        INSERT INTO users (name, email, password, role, company_id, status)
        VALUES (?, ?, ?, 'HR', ?, 'active')
    """, ("Günay Məmmədova", "hr@example.com", hash_password(hr_password), company_id)).lastrowid

    rauf_password = new_password()
    logins.append(("HR — təsdiq gözləyir", "rauf.hr@example.com", rauf_password))

    conn.execute("""
        INSERT INTO users (name, email, password, role, company_id, status)
        VALUES (?, ?, ?, 'HR', ?, 'pending')
    """, ("Rauf Əliyev", "rauf.hr@example.com", hash_password(rauf_password), company_id))

    vacancies = {
        "data": conn.execute("""
            INSERT INTO vacancies (title, department, description, requirements, status, created_by, company_id)
            VALUES (?, ?, ?, ?, 'Aktiv', ?, ?)
        """, ("Junior Data Analyst", "Analitika",
              "Satış və müştəri məlumatlarının təhlili, Power BI hesabatlarının hazırlanması.",
              "Python, SQL, Excel, Power BI, Statistika", hr_id, company_id)).lastrowid,
        "java": conn.execute("""
            INSERT INTO vacancies (title, department, description, requirements, status, created_by, company_id)
            VALUES (?, ?, ?, ?, 'Aktiv', ?, ?)
        """, ("Java Backend Developer", "IT",
              "Spring Boot əsaslı mikroservislərin hazırlanması və dəstəklənməsi.",
              "Java, Spring Boot, SQL, REST API, Git", hr_id, company_id)).lastrowid,
    }

    os.makedirs("uploads", exist_ok=True)

    interview_day = (datetime.now() + timedelta(days=3)).strftime("%d.%m.%Y")

    for cand in CANDIDATES:

        cand_password = new_password()
        logins.append((f"Namizəd — {cand['name']}", cand["email"], cand_password))

        user_id = conn.execute("""
            INSERT INTO users (name, email, password, role, status)
            VALUES (?, ?, ?, 'Namizəd', 'active')
        """, (cand["name"], cand["email"], hash_password(cand_password))).lastrowid

        candidate_id = conn.execute("""
            INSERT INTO candidates (name, email, vacancy_id, company_id, user_id, consent_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (cand["name"], cand["email"], vacancies[cand["vacancy"]], company_id, user_id)).lastrowid

        cv_path = f"uploads/demo_cv_{cand['key']}.pdf"
        make_cv_pdf(cv_path, cand)
        conn.execute("UPDATE candidates SET cv_path = ? WHERE id = ?", (cv_path, candidate_id))

        summary = json.dumps(cand["analysis"], ensure_ascii=False)
        for skill in cand["analysis"]["detected_skills"] or ["Aşkarlanan bacarıq yoxdur"]:
            conn.execute("""
                INSERT INTO reports (candidate_id, skill, score, summary)
                VALUES (?, ?, ?, ?)
            """, (candidate_id, skill, cand["analysis"]["score"], summary))

        test = cand["test"]
        if not test:
            continue

        raw = DATA_QUESTIONS if cand["vacancy"] == "data" else JAVA_QUESTIONS
        questions, key = split_questions(raw)

        fields = {
            "candidate_id": candidate_id, "user_id": user_id,
            "vacancy_id": vacancies[cand["vacancy"]], "company_id": company_id,
            "token": secrets.token_urlsafe(32), "threshold": 60,
            "questions_json": json.dumps(questions, ensure_ascii=False),
            "answer_key_json": json.dumps(key, ensure_ascii=False),
            "status": test["status"], "email_sent": 1,
        }

        if test["status"] == "Tamamlandı":
            pr = proctor(test.get("events", {}))
            integrity = max(0, 100 - sum(
                {"look_away": 5, "talking": 6, "no_face": 8, "multi_face": 15, "copy_paste": 3}[k] * v
                for k, v in pr["events"].items()
            ))
            score, final, evaluation = evaluation_for(raw, test["correct"], integrity)
            passed = evaluation["passed"]
            fields.update({
                "score": score, "integrity": integrity, "final_score": final,
                "evaluation_json": json.dumps(evaluation, ensure_ascii=False),
                "proctor_json": json.dumps(pr, ensure_ascii=False),
                "passed": 1 if passed else 0,
                "interview_status": (
                    "Müsahibəyə dəvət olunub" if test.get("invited")
                    else ("HR baxışındadır" if passed else "Uyğun deyil")
                ),
                "started_at": (datetime.now(timezone.utc) - timedelta(hours=26)).strftime("%Y-%m-%d %H:%M:%S"),
                "completed_at": (datetime.now(timezone.utc) - timedelta(hours=25, minutes=45)).strftime("%Y-%m-%d %H:%M:%S"),
            })
            if test.get("invited"):
                fields.update({
                    "interview_at": f"{interview_day} 11:00",
                    "interview_location": "Nova Tech ofisi, Nizami küç. 10 / Google Meet",
                    "interview_email_sent": 1,
                })

        if test["status"] == "Kənarlaşdırılıb":
            fields.update({
                "disqualify_reason": test["reason"], "score": 0, "final_score": 0, "passed": 0,
                "interview_status": "Uyğun deyil",
                "proctor_json": json.dumps(dict(proctor(test.get("events", {})), violation="tab_hidden"), ensure_ascii=False),
                "integrity": 90,
            })

        columns = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        conn.execute(f"INSERT INTO skill_tests ({columns}) VALUES ({marks})", list(fields.values()))

    conn.commit()
    conn.close()

    return logins, company_code


def _ensure_extra_schema(conn):
    """app.py ilk açılanda yaradılan sütun və cədvəllər."""
    conn.execute("ALTER TABLE candidates ADD COLUMN user_id INTEGER")
    conn.execute("ALTER TABLE candidates ADD COLUMN consent_at TIMESTAMP")
    conn.execute("ALTER TABLE users ADD COLUMN status TEXT")
    conn.execute("""
        CREATE TABLE skill_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            vacancy_id INTEGER NOT NULL, company_id INTEGER NOT NULL,
            token TEXT UNIQUE NOT NULL, threshold INTEGER NOT NULL,
            questions_json TEXT NOT NULL, answer_key_json TEXT NOT NULL,
            status TEXT DEFAULT 'Göndərilib', score INTEGER, evaluation_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, completed_at TIMESTAMP,
            email_sent INTEGER DEFAULT 0, email_sent_at TIMESTAMP,
            passed INTEGER, interview_status TEXT,
            interview_email_sent INTEGER DEFAULT 0, interview_email_sent_at TIMESTAMP,
            interview_at TEXT, interview_location TEXT, hr_note TEXT,
            started_at TIMESTAMP, session_nonce TEXT, proctor_json TEXT,
            integrity INTEGER, final_score INTEGER, disqualify_reason TEXT
        )
    """)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SkillProof AI demo bazası")
    parser.add_argument("--path", default=os.getenv("DB_PATH", "skillproof.db"))
    args = parser.parse_args()

    if os.path.exists(args.path):
        backup = f"{os.path.splitext(args.path)[0]}_backup_{time.strftime('%Y%m%d_%H%M%S')}.db"
        shutil.move(args.path, backup)
        print(f"Köhnə baza saxlanıldı: {backup}")

    logins, company_code = seed(args.path)

    with open(LOGINS_FILE, "w", encoding="utf-8") as file:
        file.write("SkillProof AI — demo hesabları (GİZLİ: heç yerə yükləməyin)\n")
        file.write(f"Baza: {args.path}\n")
        file.write(f"Şirkət kodu: {company_code}\n\n")
        for role, email, password in logins:
            file.write(f"{role}\n  E-mail: {email}\n  Şifrə:  {password}\n\n")

    print(f"Demo baza hazırdır: {args.path}")
    print(f"Hesablar və şifrələr: {LOGINS_FILE} (bu fayl GitHub-a yüklənmir)")
