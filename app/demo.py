"""Create fictional local accounts with independently generated passwords."""
import argparse
from getpass import getpass
import secrets

from sqlalchemy import select

from .db import (AnswerKey, Assessment, AssessmentItem, Classroom, Enrollment, Question, School, SessionLocal, User)
from .security import HASHER, allowed_username

QUESTIONS = [
    ("Sederhanakan 3*x + 5*x.", "8*x", "konsep"),
    ("Sederhanakan (x+1)^2.", "x^2+2*x+1", "konsep"),
    ("Kembangkan 2*(x+3).", "2*x+6", "konsep"),
    ("Sederhanakan x^2*x^3.", "x^5", "konsep"),
    ("Untuk 2*x+4=12, tulis nilai x.", "4", "prosedur"),
    ("Untuk 3*x-5=16, tulis nilai x.", "7", "prosedur"),
    ("Untuk 5*x+2=17, tulis nilai x.", "3", "prosedur"),
    ("Untuk x/2+1=5, tulis nilai x.", "8", "prosedur"),
    ("Hitung 7*(9-3)+8.", "50", "perhitungan"),
    ("Hitung 3/4+1/8.", "7/8", "perhitungan"),
    ("Hitung 2^4-3^2.", "7", "perhitungan"),
    ("Hitung 34-4*(3+2).", "14", "perhitungan"),
    ("Tiga buku masing-masing berharga x rupiah, ongkir 5000 rupiah. Tulis ekspresi total.", "3*x+5000", "pemahaman_soal"),
    ("Luas persegi panjang dengan lebar x dan panjang x+2. Tulis ekspresinya.", "x^2+2*x", "pemahaman_soal"),
    ("Suatu nilai x dikurangi 8 lalu hasilnya dikalikan 3. Tulis ekspresinya.", "3*x-24", "pemahaman_soal"),
    ("Siswa membeli 2 paket berisi x pensil dan 4 pensil terpisah. Tulis jumlah pensil.", "2*x+4", "pemahaman_soal"),
]


def seed(db):
    if db.scalar(select(User).where(User.username=="demo.admin")):
        return {}
    school = School(name="SMA NalarQ (fiktif)")
    db.add(school)
    db.flush()
    passwords = {}
    accounts = {}
    for role in ("admin","peneliti","guru","siswa"):
        name = f"demo.{role}"
        passwords[name] = password = secrets.token_urlsafe(15)
        accounts[role] = User(username=name,password=HASHER.hash(password),role=role,
                              school_id=school.id if role in ("siswa","guru") else None)
    db.add_all(accounts.values())
    db.flush()
    room = Classroom(name="XI Matematika",academic_period="Semester demonstrasi",school_id=school.id,
                     teacher_id=accounts["guru"].id)
    db.add(room)
    db.flush()
    db.add(Enrollment(class_id=room.id,student_id=accounts["siswa"].id))
    assessment = Assessment(title="Asesmen awal aljabar SMA",class_id=room.id)
    db.add(assessment)
    db.flush()
    for index,(prompt,key,feature) in enumerate(QUESTIONS):
        question = Question(teacher_id=accounts["guru"].id,prompt=prompt,topic="Aljabar",
                            feature=feature,difficulty="Dasar",kind="ekspresi",options=[],
                            rubric="Beri nilai benar jika bentuk eksak ekuivalen dengan kunci.")
        db.add(question)
        db.flush()
        db.add_all([AnswerKey(question_id=question.id,value=key),
                    AssessmentItem(assessment_id=assessment.id,position=index,question_id=question.id)])
    db.commit()
    return passwords


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--admin")
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.admin:
            if not allowed_username(args.admin):
                parser.error("Nama akun tidak valid.")
            password = getpass("Kata sandi admin (12–128 karakter): ")
            if not 12<=len(password)<=128 or password!=getpass("Ulang kata sandi: "):
                parser.error("Kata sandi tidak cocok atau panjang tidak valid.")
            db.add(User(username=args.admin,password=HASHER.hash(password),role="admin",school_id=None))
            db.commit()
        else:
            passwords = seed(db)
            if not passwords:
                print("Akun demo sudah tersedia.")
            for name,password in passwords.items():
                print(f"{name}\t{password}")


if __name__=="__main__":
    main()
