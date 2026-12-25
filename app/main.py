from collections import defaultdict
from contextlib import asynccontextmanager
import csv
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
from threading import Lock
from time import perf_counter
from zipfile import BadZipFile, ZipFile

import joblib
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from sqlalchemy import String, cast, delete, or_, select, update
from sqlalchemy.exc import IntegrityError

from . import maths, research, schemas as s
from .db import (Assessment, AssessmentItem, AnswerKey, Attempt, Audit, Barrier, Benchmark, Classroom, Dataset,
                 Diagnosis, Enrollment, Experiment, LoginSession, ModelArtifact, Question, Review, School, StudentAnswer, User)
from .security import (COOKIE, COOKIE_SECURE, HASHER, ORIGINS, SESSION_SECONDS, active_user, allowed_username, audit,
                       commit, database, digest, limit_login, login, roles)

ROOT = Path(__file__).resolve().parent.parent
TRAIN_LIMIT = Lock()


@asynccontextmanager
async def lifespan(app):
    app.state.bundle = joblib.load(research.MODEL)
    app.state.report = json.loads(research.REPORT.read_text())
    yield


app = FastAPI(title="NalarQ API",version="1.0",lifespan=lifespan,
              docs_url="/docs", redoc_url=None, openapi_url="/api/openapi.json")


@app.middleware("http")
async def protections(request, call_next):
    if request.method in {"POST","PUT","PATCH","DELETE"} and request.headers.get("origin") not in ORIGINS:
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail":"Asal permintaan ditolak."},status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    if request.url.path != "/docs":
        response.headers["Content-Security-Policy"] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'"
    if COOKIE_SECURE:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


def public(user):
    return {key:getattr(user,key) for key in ("id","username","role","school_id")}


def required(item):
    if item is None:
        raise HTTPException(404,"Data tidak ditemukan.")
    return item


def class_access(db,user,class_id):
    item = required(db.get(Classroom,class_id))
    if user.role == "guru" and item.teacher_id==user.id and item.school_id==user.school_id:
        return item
    if user.role == "siswa" and item.school_id==user.school_id and db.get(Enrollment,(class_id,user.id)):
        return item
    raise HTTPException(404,"Kelas tidak ditemukan.")


def own(db,model,identity,field,owner_id):
    result = db.get(model,identity)
    return required(result if result and getattr(result,field)==owner_id else None)


@app.get("/api/health")
def health():
    return {"status":"ok"}


@app.post("/api/login")
def session_create(data:s.Credentials, request:Request, response:Response, db=Depends(database)):
    limit_login(request.client.host if request.client else "local")
    user,token = login(db,data.username.lower(),data.password)
    response.set_cookie(COOKIE,token,max_age=SESSION_SECONDS,httponly=True,secure=COOKIE_SECURE,samesite="strict")
    return public(user)


@app.post("/api/logout")
def session_delete(request:Request,response:Response,db=Depends(database),user=Depends(active_user)):
    db.execute(delete(LoginSession).where(LoginSession.token_hash==digest(request.cookies[COOKIE])))
    audit(db,user,"logout","session")
    commit(db)
    response.delete_cookie(COOKIE,secure=COOKIE_SECURE,httponly=True,samesite="strict")
    return {"ok":True}


@app.get("/api/me")
def me(user=Depends(active_user)):
    return public(user)


@app.get("/api/schools")
def schools(db=Depends(database), _user=Depends(roles("admin"))):
    return list(db.scalars(select(School).order_by(School.id)))


@app.post("/api/schools")
def school_create(data:s.Name, db=Depends(database),user=Depends(roles("admin"))):
    school = School(name=data.name)
    db.add(school)
    audit(db,user,"create_school",data.name[:80])
    commit(db)
    return school


@app.get("/api/accounts")
def accounts(q:str="", page:int=Query(1,ge=1,le=100000),db=Depends(database), _user=Depends(roles("admin"))):
    stmt = select(User).where(User.username.contains(q,autoescape=True)).order_by(User.id).offset((page-1)*20).limit(21)
    rows = list(db.scalars(stmt))
    return {"items":[public(u) for u in rows[:20]],"more":len(rows)>20}


@app.post("/api/accounts")
def account_create(data:s.Account,db=Depends(database),user=Depends(roles("admin"))):
    name = data.username.lower()
    if not allowed_username(name) or len(data.password)<12:
        raise HTTPException(422,"Nama pengguna 3–80 karakter dan kata sandi minimal 12 karakter.")
    if data.role in ("guru","siswa"):
        required(db.get(School,data.school_id) if data.school_id else None)
    elif data.school_id is not None:
        raise HTTPException(422,"Pilih sekolah hanya untuk guru atau siswa.")
    account = User(username=name,password=HASHER.hash(data.password),role=data.role,school_id=data.school_id)
    db.add(account)
    audit(db,user,"create_account",name)
    commit(db)
    return public(account)


@app.get("/api/audit")
def audits(db=Depends(database),_user=Depends(roles("admin"))):
    return list(db.scalars(select(Audit).order_by(Audit.id.desc()).limit(50)))


@app.get("/api/classes")
def classes(db=Depends(database),user=Depends(roles("guru","siswa"))):
    stmt = select(Classroom).where(Classroom.school_id==user.school_id)
    if user.role=="guru":
        stmt = stmt.where(Classroom.teacher_id==user.id)
    else:
        stmt = stmt.join(Enrollment).where(Enrollment.student_id==user.id)
    return list(db.scalars(stmt.order_by(Classroom.id)))


@app.post("/api/classes")
def class_create(data:s.ClassInput,db=Depends(database),user=Depends(roles("guru"))):
    if not user.school_id or len(data.academic_period)>60 or len(data.name)>100:
        raise HTTPException(422,"Nama kelas maksimal 100 karakter dan periode maksimal 60 karakter.")
    result = Classroom(name=data.name,academic_period=data.academic_period,school_id=user.school_id,teacher_id=user.id)
    db.add(result)
    audit(db,user,"create_class",data.name[:80])
    commit(db)
    return result


@app.get("/api/classes/{class_id}/students")
def students(class_id:int,db=Depends(database),user=Depends(roles("guru"))):
    class_access(db,user,class_id)
    return [public(u) for u in db.scalars(select(User).join(Enrollment,Enrollment.student_id==User.id)
                                         .where(Enrollment.class_id==class_id).order_by(User.username))]


@app.post("/api/classes/{class_id}/students")
def enroll(class_id:int,data:s.Name,db=Depends(database),user=Depends(roles("guru"))):
    item = class_access(db,user,class_id)
    student = required(db.scalar(select(User).where(User.username==data.name.lower(),User.role=="siswa",
                                                   User.school_id==item.school_id)))
    db.add(Enrollment(class_id=item.id,student_id=student.id))
    audit(db,user,"enroll_student",item.id)
    commit(db)
    return public(student)


@app.get("/api/questions")
def questions(q:str="",db=Depends(database),user=Depends(roles("guru"))):
    return list(db.scalars(select(Question).where(Question.teacher_id==user.id,Question.prompt.contains(q,autoescape=True))
                           .order_by(Question.id.desc()).limit(100)))


@app.post("/api/questions")
def question_create(data:s.QuestionInput,db=Depends(database),user=Depends(roles("guru"))):
    if data.kind=="ekspresi":
        try:
            maths.expression(data.key)
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc
    item = Question(teacher_id=user.id,**data.model_dump(exclude={"key"}))
    db.add(item)
    db.flush()
    db.add(AnswerKey(question_id=item.id,value=data.key))
    audit(db,user,"create_question",item.id)
    commit(db)
    return item


@app.get("/api/assessments")
def assessments(db=Depends(database),user=Depends(roles("guru","siswa"))):
    stmt = select(Assessment).join(Classroom).where(Classroom.school_id==user.school_id)
    if user.role=="guru":
        stmt = stmt.where(Classroom.teacher_id==user.id)
    else:
        stmt = stmt.join(Enrollment,Enrollment.class_id==Classroom.id).where(Enrollment.student_id==user.id)
    return list(db.scalars(stmt.order_by(Assessment.id.desc())))


@app.post("/api/assessments")
def assessment_create(data:s.AssessmentInput,db=Depends(database),user=Depends(roles("guru"))):
    class_access(db,user,data.class_id)
    if len(set(data.question_ids))!=len(data.question_ids):
        raise HTTPException(422,"Soal dalam tes harus unik.")
    for ident in data.question_ids:
        own(db,Question,ident,"teacher_id",user.id)
    item = Assessment(title=data.title,class_id=data.class_id)
    db.add(item)
    db.flush()
    db.add_all([AssessmentItem(assessment_id=item.id,position=i,question_id=q) for i,q in enumerate(data.question_ids)])
    audit(db,user,"create_assessment",item.id)
    commit(db)
    return item


def get_assessment(db,user,ident):
    item = required(db.get(Assessment,ident))
    class_access(db,user,item.class_id)
    return item


def items(db,ident):
    return list(db.scalars(select(Question).join(AssessmentItem).where(AssessmentItem.assessment_id==ident)
                           .order_by(AssessmentItem.position)))


@app.get("/api/assessments/{ident}")
def assessment_detail(ident:int,db=Depends(database),user=Depends(roles("guru","siswa"))):
    item = get_assessment(db,user,ident)
    fields = ("id","prompt","topic","difficulty","kind","options")
    return {"id":item.id,"title":item.title,"questions":[{k:getattr(q,k) for k in fields} for q in items(db,ident)]}


def run_diagnosis(db, attempt, bundle):
    sources = defaultdict(list)
    for answer,question in db.execute(select(StudentAnswer,Question).join(Question)
                                      .where(StudentAnswer.attempt_id==attempt.id)):
        if answer.correct is not None:
            sources[question.feature].append((answer,question))
    observed = []
    evidence = {}
    for feature in research.FEATURES:
        records = sources[feature]
        errors = sum(not a.correct for a,_ in records)
        rate = errors/len(records) if len(records)>=2 else None
        observed.append(rate)
        evidence[feature] = {"dinilai":len(records),"salah":errors,"rasio":rate,
                             "materi":sorted({q.topic for _,q in records}),
                             "butir_salah":[q.id for a,q in records if not a.correct]}
    scores, deltas = [], {}
    if sum(value is not None for value in observed)>=3:
        probability, local = research.inference(bundle,observed)
        scores = [research.LABELS[i] for i,p in enumerate(probability) if observed[i] is not None and p>=.5]
        deltas = {label:{name:round(float(local[i,j]),4) for j,name in enumerate(research.FEATURES)
                         if observed[j] is not None} for i,label in enumerate(research.LABELS) if label in scores}
    categories = scores or (["Bukti belum cukup"] if sum(v is not None for v in observed)<3 else ["Pola dominan belum terdeteksi"])
    recs = []
    for label in scores:
        task,success = research.PROMPTS[label]
        i = research.LABELS.index(label)
        detail = evidence[research.FEATURES[i]]
        recs.append(dict(category=label,reason=f"{detail['salah']} dari {detail['dinilai']} butir terkait dijawab salah.",
                         goal=task,success=success,priority="utama" if detail["rasio"]>=.75 else "lanjutan",
                         topics=detail["materi"]))
    previous = db.get(Diagnosis,attempt.id)
    if previous:
        db.delete(previous)
        db.flush()
    db.add(Diagnosis(attempt_id=attempt.id,evidence=evidence,categories=categories,sensitivity=deltas,
                     recommendations=recs,model_version=bundle["version"]))


@app.post("/api/assessments/{ident}/submit")
def submit(ident:int,data:s.Submission,request:Request,db=Depends(database),user=Depends(roles("siswa"))):
    item = get_assessment(db,user,ident)
    qs = items(db,item.id)
    if set(data.answers)-{q.id for q in qs}:
        raise HTTPException(422,"Respons memuat soal di luar tes.")
    attempt = Attempt(assessment_id=item.id,student_id=user.id)
    db.add(attempt)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409,"Tes ini sudah dikirim.") from exc
    for q in qs:
        answer = data.answers.get(q.id,s.AnswerInput())
        key = required(db.get(AnswerKey,q.id)).value
        correct = None
        if q.kind=="opsi":
            correct = answer.value==key
        elif q.kind=="ekspresi":
            correct = maths.equivalent(answer.value,key)
        db.add(StudentAnswer(attempt_id=attempt.id,question_id=q.id,value=answer.value,work=answer.work,correct=correct))
    db.flush()
    run_diagnosis(db,attempt,request.app.state.bundle)
    audit(db,user,"attempt_submitted",attempt.id)
    commit(db)
    return {"id":attempt.id}


def get_attempt(db,user,ident,lock=False):
    query = select(Attempt).where(Attempt.id==ident)
    if lock:
        query = query.with_for_update()
    attempt = required(db.scalar(query))
    get_assessment(db,user,attempt.assessment_id)
    if user.role=="siswa" and attempt.student_id!=user.id:
        raise HTTPException(404,"Pengerjaan tidak ditemukan.")
    return attempt


@app.get("/api/attempts")
def attempts(db=Depends(database),user=Depends(roles("guru","siswa"))):
    query = (select(Attempt,Assessment,User.username).join(Assessment).join(Classroom)
             .join(User,User.id==Attempt.student_id).where(Classroom.school_id==user.school_id))
    condition = Classroom.teacher_id==user.id if user.role=="guru" else Attempt.student_id==user.id
    return [{"id":a.id,"title":ass.title,"student":name,"created_at":a.created_at}
            for a,ass,name in db.execute(query.where(condition).order_by(Attempt.id.desc()).limit(100))]


@app.get("/api/attempts/{ident}")
def attempt_detail(ident:int,db=Depends(database),user=Depends(roles("guru","siswa"))):
    attempt = get_attempt(db,user,ident)
    reviews = list(db.scalars(select(Review).where(Review.attempt_id==ident).order_by(Review.id.desc())))
    diagnosis = required(db.get(Diagnosis,ident))
    result = {"id":ident,"review":reviews[0] if reviews else None}
    if user.role=="guru":
        result["diagnosis"] = diagnosis
        result["answers"] = [{"id":a.question_id,"value":a.value,"work":a.work,"correct":a.correct,
                              "prompt":q.prompt,"kind":q.kind,"rubric":q.rubric,"key":k.value}
                             for a,q,k in db.execute(select(StudentAnswer,Question,AnswerKey).select_from(StudentAnswer)
                                                    .join(Question,StudentAnswer.question_id==Question.id)
                                                    .join(AnswerKey,AnswerKey.question_id==Question.id)
                                                    .where(StudentAnswer.attempt_id==attempt.id).order_by(Question.id))]
        result["reviews"] = reviews
    elif reviews and reviews[0].decision=="disetujui":
        result["recommendations"] = diagnosis.recommendations
    return result


@app.post("/api/attempts/{ident}/grade/{question_id}")
def manual_grade(ident:int,question_id:int,data:s.ManualGrade,request:Request,
                 db=Depends(database),user=Depends(roles("guru"))):
    attempt = get_attempt(db,user,ident,lock=True)
    answer = required(db.get(StudentAnswer,(ident,question_id)))
    answer.correct = data.correct
    db.flush()
    run_diagnosis(db,attempt,request.app.state.bundle)
    db.add(Review(attempt_id=ident,teacher_id=user.id,decision="menunggu",note="Diagnosis dihitung ulang setelah penilaian guru."))
    audit(db,user,"grade_answer",ident)
    commit(db)
    return {"ok":True}


@app.post("/api/attempts/{ident}/review")
def review(ident:int,data:s.ReviewInput,db=Depends(database),user=Depends(roles("guru"))):
    get_attempt(db,user,ident,lock=True)
    db.add(Review(attempt_id=ident,teacher_id=user.id,**data.model_dump()))
    audit(db,user,"review_diagnosis",ident)
    commit(db)
    return {"ok":True}


@app.post("/api/classes/{class_id}/barriers")
def barrier_create(class_id:int,data:s.BarrierInput,db=Depends(database),user=Depends(roles("guru","siswa"))):
    class_access(db,user,class_id)
    student_id = user.id if user.role=="siswa" else data.student_id
    required(db.get(Enrollment,(class_id,student_id)) if student_id else None)
    row = Barrier(class_id=class_id,student_id=student_id,recorded_by=user.id,
                  source="laporan_siswa" if user.role=="siswa" else "observasi_guru",values=data.values)
    db.add(row)
    audit(db,user,"record_barrier",class_id)
    commit(db)
    return {"id":row.id}


@app.get("/api/classes/{class_id}/barriers")
def barriers(class_id:int,db=Depends(database),user=Depends(roles("guru","siswa"))):
    class_access(db,user,class_id)
    stmt = select(Barrier).where(Barrier.class_id==class_id)
    if user.role=="siswa":
        stmt = stmt.where(Barrier.student_id==user.id,Barrier.recorded_by==user.id)
    return list(db.scalars(stmt.order_by(Barrier.id.desc()).limit(100)))


@app.post("/api/maths")
def math_solve(data:s.MathPrompt,_user=Depends(active_user)):
    try:
        return maths.solve(data.mode,data.prompt)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@app.post("/api/benchmarks")
def benchmark_run(data:s.BenchmarkInput,db=Depends(database),user=Depends(roles("guru"))):
    predictions = []
    for item in data.items:
        start = perf_counter()
        try:
            result = maths.solve(item.mode,item.prompt)
        except ValueError as exc:
            result = {"unsupported":str(exc),"steps":[],"answers":[],"answer":None,"verified":False}
        predictions.append({**item.model_dump(),**result,"seconds":perf_counter()-start})
    run = Benchmark(teacher_id=user.id,predictions=predictions,report=None)
    db.add(run)
    db.flush()
    audit(db,user,"benchmark_run",run.id)
    commit(db)
    return run


@app.get("/api/benchmarks")
def benchmarks(db=Depends(database),user=Depends(roles("guru"))):
    return [{"id":b.id,"graded":b.report is not None,"created_at":b.created_at} for b in db.scalars(
        select(Benchmark).where(Benchmark.teacher_id==user.id).order_by(Benchmark.id.desc()).limit(50))]


@app.get("/api/benchmarks/{ident}")
def benchmark(ident:int,db=Depends(database),user=Depends(roles("guru"))):
    return own(db,Benchmark,ident,"teacher_id",user.id)


@app.post("/api/benchmarks/{ident}/compare")
def benchmark_compare(ident:int,data:s.BenchmarkKeys,db=Depends(database),user=Depends(roles("guru"))):
    run = required(db.scalar(select(Benchmark).where(Benchmark.id==ident,Benchmark.teacher_id==user.id).with_for_update()))
    if run.report is not None:
        raise HTTPException(409,"Benchmark telah dibandingkan.")
    details = []
    for pred,key in zip(run.predictions,data.items,strict=True):
        try:
            if pred["mode"]=="persamaan":
                if key.expected!="∅":
                    for answer in key.expected.split(","):
                        maths.expression(answer)
            else:
                maths.expression(maths.strip_constant(key.expected) if pred["mode"]=="integral" else key.expected)
        except ValueError as exc:
            raise HTTPException(422,f"Kunci butir {len(details)+1}: {exc}") from exc
        correct = (not pred.get("unsupported") and maths.grade(pred["mode"],pred["answers"],key.expected))
        details.append({**key.model_dump(),"correct":correct})
    report = dict(correct=sum(r["correct"] for r in details), unsupported=sum("unsupported" in p for p in run.predictions),
                  step_score=sum(r["step_score"] for r in details), details=details)
    previous = or_(Benchmark.report.is_(None), cast(Benchmark.report,String)=="null")
    updated = db.execute(update(Benchmark).where(Benchmark.id==ident,previous).values(report=report))
    if updated.rowcount != 1:
        raise HTTPException(409,"Benchmark telah dibandingkan.")
    audit(db,user,"benchmark_compare",ident)
    commit(db)
    return report


@app.get("/api/datasets")
def datasets(db=Depends(database),user=Depends(roles("peneliti"))):
    rows = db.scalars(select(Dataset).where(Dataset.owner_id==user.id).order_by(Dataset.id.desc()).limit(50))
    return [{"id":r.id,"name":r.name,"provenance":r.provenance,"sha256":r.sha256,"duplicates":r.duplicates,
             "stats":research.statistics(r.records)} for r in rows]


def read_dataset(data, kind):
    if kind=="csv":
        return research.parse_rows(csv.reader(StringIO(data.decode("utf-8-sig")),strict=True))
    with ZipFile(BytesIO(data)) as zipped:
        if len(zipped.infolist())>40 or sum(entry.file_size for entry in zipped.infolist())>5_000_000:
            raise ValueError("Workbook melebihi batas ukuran.")
    book = load_workbook(BytesIO(data),read_only=True,data_only=True,keep_links=False)
    try:
        sheet = book.active
        if sheet.max_column != len(research.HEADERS) or not sheet.max_row or sheet.max_row>501:
            raise ValueError("Ukuran lembar tidak sesuai templat.")
        return research.parse_rows(sheet.iter_rows(min_row=1,max_row=sheet.max_row,min_col=1,
                                                    max_col=len(research.HEADERS),values_only=True))
    finally:
        book.close()


@app.post("/api/datasets")
async def dataset_import(request:Request,name:str=Query(min_length=1,max_length=120),
                         provenance:str=Query(min_length=1,max_length=240),kind:str=Query(pattern="^(csv|xlsx)$"),
                         db=Depends(database),user=Depends(roles("peneliti"))):
    from starlette.concurrency import run_in_threadpool
    from xml.etree.ElementTree import ParseError
    data = bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>700_000:
            raise HTTPException(413,"Batas unggahan 700 kB.")
        data.extend(chunk)
    try:
        rows,duplicates = await run_in_threadpool(read_dataset,data,kind)
    except (ValueError, UnicodeError, csv.Error, BadZipFile, InvalidFileException, KeyError, ParseError) as exc:
        raise HTTPException(422,"Dataset gagal dibaca. Periksa format dan templat.") from exc
    checksum = hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()
    item = Dataset(owner_id=user.id,name=name,provenance=provenance,records=rows,duplicates=duplicates,sha256=checksum)
    db.add(item)
    audit(db,user,"import_dataset",checksum)
    commit(db)
    return {"id":item.id,"rows":len(rows),"duplicates":duplicates,"sha256":checksum}


@app.get("/api/datasets/{ident}")
def dataset_export(ident:int,db=Depends(database),user=Depends(roles("peneliti"))):
    item = own(db,Dataset,ident,"owner_id",user.id)
    stream = StringIO()
    csv.writer(stream).writerows([research.HEADERS,*item.records])
    return Response(stream.getvalue(),media_type="text/csv",headers={"Content-Disposition":f'attachment; filename="dataset-{ident}.csv"'})


@app.get("/api/dataset-template")
def template(_user=Depends(roles("peneliti"))):
    return FileResponse(research.DATA,media_type="text/csv",filename="nalarq-synthetic.csv")


@app.get("/api/experiments")
def experiments(request:Request,db=Depends(database),user=Depends(roles("peneliti"))):
    runs = db.scalars(select(Experiment).where(Experiment.owner_id==user.id).order_by(Experiment.id.desc()).limit(20))
    return [{"id":r.id,"dataset_id":r.dataset_id,"report":r.report,"created_at":r.created_at} for r in runs] + [
        {"id":0,"dataset_id":None,"report":request.app.state.report,"created_at":None}]


@app.get("/api/experiments/{ident}")
def experiment_report(ident:int,request:Request,db=Depends(database),user=Depends(roles("peneliti"))):
    report = own(db,Experiment,ident,"owner_id",user.id).report if ident else request.app.state.report
    return Response(json.dumps(report,ensure_ascii=False),media_type="application/json",
                    headers={"Content-Disposition":f'attachment; filename="experiment-{ident}.json"'})


@app.post("/api/experiments")
def train(data:s.Training,db=Depends(database),user=Depends(roles("peneliti"))):
    if not TRAIN_LIMIT.acquire(blocking=False):
        raise HTTPException(409,"Eksperimen lain sedang berjalan.")
    try:
        if data.dataset_id is not None:
            rows = own(db,Dataset,data.dataset_id,"owner_id",user.id).records
        else:
            with research.DATA.open(newline="") as handle:
                next_rows = list(csv.reader(handle))[1:]
            rows = [[r[0],*[float(v) if v else None for v in r[1:5]],*map(int,r[5:])] for r in next_rows]
        report,bundle = research.fit(rows,data.seed,data.qubits,data.depth)
        output = BytesIO()
        joblib.dump(bundle,output,compress=3)
        run = Experiment(owner_id=user.id,dataset_id=data.dataset_id,report=report)
        db.add(run)
        db.flush()
        db.add(ModelArtifact(experiment_id=run.id,version=report["model_version"],content=output.getvalue()))
        audit(db,user,"run_experiment",run.id)
        commit(db)
        return {"id":run.id,"report":report}
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    finally:
        TRAIN_LIMIT.release()


@app.get("/api/experiments/{ident}/model")
def experiment_model(ident:int,db=Depends(database),user=Depends(roles("peneliti"))):
    if ident==0:
        return FileResponse(research.MODEL,media_type="application/octet-stream",filename="nalarq-initial.joblib")
    own(db,Experiment,ident,"owner_id",user.id)
    item = required(db.get(ModelArtifact,ident))
    return Response(item.content,media_type="application/octet-stream",
                    headers={"Content-Disposition":f'attachment; filename="nalarq-{item.version}.joblib"'})


@app.post("/api/circuits/simulate")
def simulation(data:s.Simulation,_user=Depends(roles("peneliti"))):
    return research.simulate(**data.model_dump())


if (ROOT/"frontend"/"dist"/"index.html").is_file():
    app.mount("/assets",StaticFiles(directory=ROOT/"frontend"/"dist"/"assets"),name="assets")

    @app.get("/",include_in_schema=False)
    def ui():
        return FileResponse(ROOT/"frontend"/"dist"/"index.html",headers={"Cache-Control":"no-cache"})
