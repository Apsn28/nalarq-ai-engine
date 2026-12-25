from pathlib import Path
import csv
import io
import json

from app.demo import QUESTIONS
from app.research import HEADERS


def test_auth_roles_and_school_isolation(clients,login_as):
    client,_ = clients
    assert client.get("/api/me").status_code==401
    assert client.post("/api/login",headers={"Origin":"http://other.test"},
                       json={"username":"demo.guru","password":"unused"}).status_code==403
    login_as("siswa")
    assert client.get("/api/audit").status_code==403
    assert client.get("/api/experiments").status_code==403
    test = client.get("/api/assessments").json()[0]
    assert all("key" not in q and "rubric" not in q for q in client.get(f"/api/assessments/{test['id']}").json()["questions"])
    login_as("admin")
    school_id=client.post("/api/schools",json={"name":"Sekolah kedua"}).json()["id"]
    data={"username":"guru.lain","password":"Fixture-secondary-951","school_id":school_id,"role":"guru"}
    assert client.post("/api/accounts",json=data).status_code==200
    assert client.post("/api/login",json={"username":data["username"],"password":data["password"]}).status_code==200
    assert client.get(f"/api/assessments/{test['id']}").status_code==404
    assert client.get("/api/classes").json()==[]
    assert client.post("/api/logout").status_code==200
    assert client.get("/api/me").status_code==401


def test_assessment_diagnosis_review_and_release(login_as):
    client=login_as("siswa")
    test=client.get("/api/assessments").json()[0]
    questions=client.get(f"/api/assessments/{test['id']}").json()["questions"]
    answers={q["id"]:{"value":("0" if i<12 else QUESTIONS[i][1]),"work":"Langkah contoh"} for i,q in enumerate(questions)}
    payload={"answers":answers}
    sent=client.post(f"/api/assessments/{test['id']}/submit",json=payload)
    assert sent.status_code==200,sent.text
    ident=sent.json()["id"]
    path=f"/api/attempts/{ident}"
    assert client.post(f"/api/assessments/{test['id']}/submit",json=payload).status_code==409
    assert "diagnosis" not in client.get(path).json()
    login_as("guru")
    assert client.get("/api/attempts").json()[0]["id"]==ident
    detail=client.get(path).json()
    assert detail["diagnosis"]["evidence"]["konsep"]["rasio"]==1.
    assert "Konsep" in detail["diagnosis"]["categories"]
    assert detail["diagnosis"]["recommendations"]
    assert detail["answers"][0]["rubric"]
    assert client.post(path+"/review",json={"decision":"disetujui","note":"Latih konsep."}).status_code==200
    login_as("siswa")
    personal=client.get(path).json()
    assert personal["recommendations"] and not personal.get("answers")
    login_as("guru")
    assert client.post(path+f"/grade/{questions[0]['id']}",json={"correct":True}).status_code==200
    assert client.get(path).json()["diagnosis"]["evidence"]["konsep"]["rasio"]==.75
    login_as("siswa")
    assert "recommendations" not in client.get(path).json()


def test_30_item_benchmark_persists_before_keys(login_as):
    client=login_as("guru")
    fixtures=json.loads(Path("data/benchmark-sample.json").read_text())
    data={"items":[{"mode":mode,"prompt":prompt} for mode,prompt,_ in fixtures]}
    result=client.post("/api/benchmarks",json=data)
    assert result.status_code==200,result.text
    path=f"/api/benchmarks/{result.json()['id']}"
    stored=client.get(path).json()
    assert len(stored["predictions"])==30 and stored["report"] is None
    assert all("expected" not in pred for pred in stored["predictions"])
    keys={"items":[{"expected":expected,"rubric":"Soal uji otomatis","notes":"Langkah belum dinilai guru","step_score":0}
                   for _,_,expected in fixtures]}
    compared=client.post(path+"/compare",json=keys)
    assert compared.status_code==200,compared.text
    assert compared.json()["correct"]==28 and compared.json()["unsupported"]==2
    assert client.post(path+"/compare",json=keys).status_code==409


def test_research_api_and_barriers(login_as):
    client=login_as("peneliti")
    assert client.get("/api/experiments").json()[0]["report"]["stats"]["groups"]==150
    file=io.StringIO()
    csv.writer(file).writerows([HEADERS,["fixture-group",0,1,None,0,0,1,0,0]])
    response=client.post("/api/datasets?kind=csv&name=Uji&provenance=Sintetis",content=file.getvalue())
    assert response.status_code==200,response.text
    exported=client.get("/api/datasets/"+str(response.json()["id"])).text
    assert "fixture-group" not in exported and "group-001" in exported
    response=client.post("/api/circuits/simulate",json={"values":[0,0,0,0],"qubits":2,"shots":256})
    assert response.json()["distribution"]["00"]==[1.,256]
    run=client.post("/api/experiments",json={"seed":42,"qubits":2})
    assert run.status_code==200,run.text
    assert run.json()["report"]["qubits"]==2
    url = f"/api/experiments/{run.json()['id']}/model"
    assert client.get(url).status_code==200
    assert len(client.get(url).content)>10000
    login_as("siswa")
    assert client.get(url).status_code==403
    class_id=client.get("/api/classes").json()[0]["id"]
    assert client.post(f"/api/classes/{class_id}/barriers",json={"values":{"akses":2,"waktu":2,"konsentrasi":4,"prasyarat":3}}).status_code==200
    login_as("guru")
    assert client.get(f"/api/classes/{class_id}/barriers").json()[0]["source"]=="laporan_siswa"


def test_teacher_creates_class_bank_and_assessment(login_as):
    client=login_as("guru")
    created=client.post("/api/classes",json={"name":"XI Uji","academic_period":"Semester uji"})
    assert created.status_code==200
    class_id=created.json()["id"]
    assert client.post(f"/api/classes/{class_id}/students",json={"name":"demo.siswa"}).status_code==200
    question={"prompt":"Pilih hasil 6 + 7.","topic":"Aritmetika","kind":"opsi","feature":"perhitungan",
              "difficulty":"Dasar","options":["13","16"],"rubric":"Cocokkan dengan opsi benar.","key":"13"}
    created=client.post("/api/questions",json=question)
    assert created.status_code==200
    assert "key" not in created.json()
    question_id=created.json()["id"]
    payload={"title":"Penjumlahan","class_id":class_id,"question_ids":[question_id]}
    created=client.post("/api/assessments",json=payload)
    assert created.status_code==200
    ident=created.json()["id"]
    login_as("siswa")
    assert client.get(f"/api/assessments/{ident}").json()["questions"][0]["options"]==["13","16"]
    sent=client.post(f"/api/assessments/{ident}/submit",json={"answers":{question_id:{"value":"13"}}})
    assert sent.status_code==200
    login_as("guru")
    diagnosis=client.get(f"/api/attempts/{sent.json()['id']}").json()["diagnosis"]
    assert diagnosis["categories"]==["Bukti belum cukup"]
    assert diagnosis["evidence"]["perhitungan"]["dinilai"]==1
