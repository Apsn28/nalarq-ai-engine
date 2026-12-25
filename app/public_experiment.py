"""Separate single-target experiment using UCI Student Performance (math course)."""
import argparse
import csv
import hashlib
import json
from io import BytesIO, TextIOWrapper
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .research import ROOT

SOURCE = "https://archive.ics.uci.edu/static/public/320/student+performance.zip"
FEATURES = ("studytime","failures","schoolsup","activities")


def extract(archive, destination):
    with ZipFile(BytesIO(archive)) as outer:
        nested = outer.read("student.zip")
    with ZipFile(BytesIO(nested)) as inner:
        with inner.open("student-mat.csv") as handle:
            source = csv.DictReader(TextIOWrapper(handle,encoding="utf-8"),delimiter=";")
            rows = [{**{name:row[name] for name in FEATURES}, "lulus_g3":int(int(row["G3"])>=10)} for row in source]
    with destination.open("w",newline="") as handle:
        writer = csv.DictWriter(handle,fieldnames=[*FEATURES,"lulus_g3"])
        writer.writeheader()
        writer.writerows(rows)


def evaluate(path):
    payload = path.read_bytes()
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    x = [[float(r[f]) if f in ("studytime","failures") else int(r[f]=="yes") for f in FEATURES] for r in rows]
    y = [int(r["lulus_g3"]) for r in rows]
    train_x,test_x,train_y,test_y = train_test_split(x,y,test_size=.2,random_state=42,stratify=y)
    models = (("Majoritas",DummyClassifier(strategy="most_frequent")),
              ("Logistik",make_pipeline(StandardScaler(),LogisticRegression(random_state=42,class_weight="balanced"))))
    scores = []
    for name,model in models:
        model.fit(train_x,train_y)
        prediction=model.predict(test_x)
        scores.append({"model":name,"accuracy":accuracy_score(test_y,prediction),
                       "balanced_accuracy":balanced_accuracy_score(test_y,prediction),
                       "macro_f1":f1_score(test_y,prediction,average="macro"),
                       "confusion":confusion_matrix(test_y,prediction,labels=[0,1]).tolist()})
    return {"source":SOURCE,"license":"CC BY 4.0","citation":"Cortez, P. (2008). Student Performance. UCI Machine Learning Repository. doi:10.24432/C5TG7T.",
            "target":"G3 >= 10","features":FEATURES,"seed":42,"rows":len(rows),"train":len(train_y),"test":len(test_y),
            "positive":int(np.sum(y)),"missing":int(sum(not r[f] for r in rows for f in (*FEATURES,"lulus_g3"))),
            "sha256":hashlib.sha256(payload).hexdigest(),"scores":scores}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-zip",type=Path)
    parser.add_argument("--download",action="store_true")
    options=parser.parse_args()
    path=ROOT/"data"/"uci-student-mat-minimal.csv"
    if options.source_zip:
        extract(options.source_zip.read_bytes(),path)
    elif options.download:
        with urlopen(SOURCE,timeout=20) as response:
            extract(response.read(),path)
    report=evaluate(path)
    (ROOT/"artifacts"/"uci-grade-report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
