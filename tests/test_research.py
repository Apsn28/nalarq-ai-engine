import json
from io import BytesIO

import numpy as np
from openpyxl import Workbook
from qiskit.quantum_info import Statevector

from app import research
from app.main import read_dataset


def test_reproduces_holdout_and_models():
    report,bundle = research.fit(list(research.synthetic()))
    stored = json.loads(research.REPORT.read_text())
    assert report["dataset_sha256"]==stored["dataset_sha256"]
    assert report["model_version"]==stored["model_version"]
    assert [s["macro_f1"] for s in report["scores"]]==[s["macro_f1"] for s in stored["scores"]]
    partitions = list(map(set,report["groups"].values()))
    assert len(set.union(*partitions))==sum(map(len,partitions))==150
    scores,deltas = research.inference(bundle,[1,.1,None,.8])
    assert scores.shape==(4,) and deltas.shape==(4,4)
    assert np.all((0<=scores)&(scores<=1))


def test_quantum_kernel_and_measurement():
    q = research.circuit([np.pi/2,0,0,0],2)
    reference = Statevector.from_label("00").evolve(q)
    state = research.states([[np.pi/2,0,0,0],[0,0,0,0]],2)
    assert np.allclose(state[0],reference.data)
    gram=research.kernel(state,state)
    assert np.allclose(np.diag(gram),1)
    assert np.allclose(gram[0,1],.5)
    assert np.all(np.linalg.eigvalsh(gram)>=-1e-12)
    ideal = research.simulate([0]*4,2,1,256,0,42)
    assert ideal["distribution"]["00"]==[1.,256]
    imperfect = research.simulate([0]*4,2,1,256,1,42)
    assert sum(val[1] for val in imperfect["distribution"].values())==256
    assert len([v for v in imperfect["distribution"].values() if v[1]])==4


def test_xlsx_anonymization_and_deduplication():
    sheet = Workbook()
    fields = ["fixture-name",0,None,1,.5,0,1,0,1]
    for row in [research.HEADERS,fields,fields]:
        sheet.active.append(row)
    payload = BytesIO()
    sheet.save(payload)
    rows,duplicates = read_dataset(payload.getvalue(),"xlsx")
    assert rows==[["group-001",0.,None,1.,.5,0,1,0,1]]
    assert duplicates==1


def test_variational_state_matches_qiskit():
    from app.variational import Variational, ansatz_circuit

    angles = [.7,.4,-.2,.9]
    theta = np.random.default_rng(40).normal(size=8)
    optimized = Variational(4)
    expectation = optimized.expectations(research.states([angles]),theta)[0]
    circuit = ansatz_circuit(research.circuit(angles),theta)
    exact = Statevector.from_instruction(circuit).probabilities() @ optimized.observable
    assert np.allclose(expectation,exact)
