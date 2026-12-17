
import sqlite3
import secrets

DB_NAME = "skillproof.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def generate_company_code():
    return "SP-" + secrets.token_hex(3).upper()


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # Şirkətlər
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # İstifadəçilər
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            company_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    # Vakansiyalar
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vacancies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            department TEXT,
            description TEXT,
            requirements TEXT,
            status TEXT DEFAULT 'Aktiv',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_by INTEGER,
            company_id INTEGER,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    # Namizədlər
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            vacancy_id INTEGER,
            cv_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            company_id INTEGER,
            FOREIGN KEY (vacancy_id) REFERENCES vacancies(id),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
    """)

    # Köhnə hesabatlar - saxlanılır
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER,
            skill TEXT,
            score INTEGER,
            summary TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id) REFERENCES candidates(id)
        )
    """)

    # YENİ: Ətraflı analiz tarixçəsi
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidate_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            vacancy_id INTEGER,
            required_skills TEXT,
            detected_skills TEXT,
            matched_skills TEXT,
            missing_skills TEXT,
            score INTEGER DEFAULT 0,
            summary TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id) REFERENCES candidates(id),
            FOREIGN KEY (vacancy_id) REFERENCES vacancies(id)
        )
    """)

    # Köhnə bazaya yeni sütunların əlavə olunması
    migrations = {
        "users": [
            ("company_id", "INTEGER"),
        ],
        "vacancies": [
            ("created_by", "INTEGER"),
            ("company_id", "INTEGER"),
        ],
        "candidates": [
            ("company_id", "INTEGER"),
        ],
    }

    for table, columns in migrations.items():

        existing_columns = [
            row[1]
            for row in cursor.execute(
                f"PRAGMA table_info({table})"
            ).fetchall()
        ]

        for column_name, column_type in columns:

            if column_name not in existing_columns:

                cursor.execute(
                    f"ALTER TABLE {table} "
                    f"ADD COLUMN {column_name} {column_type}"
                )

    # Axtarışları sürətləndirmək üçün indekslər
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_analyses_candidate
        ON candidate_analyses(candidate_id, id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_analyses_vacancy
        ON candidate_analyses(vacancy_id)
    """)

    conn.commit()

    # Köhnə HR hesablarını şirkətə bağlamaq
    old_hr = cursor.execute("""
        SELECT id
        FROM users
        WHERE role = 'HR' AND company_id IS NULL
    """).fetchall()

    old_vacancies = cursor.execute("""
        SELECT id
        FROM vacancies
        WHERE company_id IS NULL
    """).fetchall()

    if old_hr or old_vacancies:

        legacy_company = cursor.execute("""
            SELECT id
            FROM companies
            ORDER BY id
            LIMIT 1
        """).fetchone()

        if legacy_company:
            company_id = legacy_company[0]

        else:
            company_code = generate_company_code()

            cursor.execute("""
                INSERT INTO companies (name, code)
                VALUES (?, ?)
            """, (
                "Mövcud SkillProof şirkəti",
                company_code
            ))

            company_id = cursor.lastrowid

        cursor.execute("""
            UPDATE users
            SET company_id = ?
            WHERE role = 'HR' AND company_id IS NULL
        """, (company_id,))

        cursor.execute("""
            UPDATE vacancies
            SET company_id = ?
            WHERE company_id IS NULL
        """, (company_id,))

        cursor.execute("""
            UPDATE candidates
            SET company_id = (
                SELECT company_id
                FROM vacancies
                WHERE vacancies.id = candidates.vacancy_id
            )
            WHERE company_id IS NULL
        """)

        conn.commit()

    conn.close()


if __name__ == "__main__":
    create_tables()
    print("SkillProof AI database hazırdır.")
