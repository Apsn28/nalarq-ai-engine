"""Reproducible grouped comparison. All learned transforms fit on training only."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import qiskit
import sklearn
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, multilabel_confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .variational import Variational, ansatz_circuit

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "synthetic.csv"
MODEL = ROOT / "artifacts" / "model.joblib"
REPORT = ROOT / "artifacts" / "experiment.json"
FEATURES = ("konsep", "prosedur", "perhitungan", "pemahaman_soal")
LABELS = ("Konsep", "Prosedur", "Perhitungan", "Pemahaman soal")
HEADERS = ("group_id", *FEATURES, *("label_"+feature for feature in FEATURES))
PROMPTS = {
    "Konsep": ("Ulangi konsep dan contoh penyangkal.", "Jelaskan alasan pada 3 dari 4 contoh baru."),
    "Prosedur": ("Latih langkah penyelesaian dengan contoh bertahap.", "Kerjakan 3 dari 4 soal tanpa melewati langkah."),
    "Perhitungan": ("Latih operasi dasar dan substitusi untuk memeriksa hasil.", "Periksa dan benarkan 4 dari 5 perhitungan."),
    "Pemahaman soal": ("Tandai informasi diketahui, pertanyaan, dan model matematika.", "Terjemahkan 3 dari 4 soal cerita ke model yang sesuai."),
}


def synthetic(seed=42, groups=150):
    rng = np.random.default_rng(seed)
    for group in range(groups):
        latent = rng.normal(0, 1, 4) + rng.normal(0, .55)
        for _ in range(3):
            difficulty = rng.normal(0, .32)
            ability = latent + rng.normal(0, .36, 4) + difficulty
            links = .22*np.roll(latent, 1)
            labels = (ability + links + rng.normal(0,.6,4) > [.6,.85,1.05,1.2]).astype(int)
            rates = 1/(1+np.exp(-(ability + rng.normal(0,.75,4) - .6)))
            counts = rng.binomial(4, rates) / 4
            missing = rng.random(4) < .07
            yield [f"sim-{group:03}", *[None if null else float(n) for n,null in zip(counts,missing)], *map(int, labels)]


def parse_rows(rows):
    raw = list(rows)
    if not raw or list(raw[0]) != list(HEADERS):
        raise ValueError("Kolom wajib sesuai templat dataset sintetis.")
    if len(raw) > 501:
        raise ValueError("Batas dataset 500 baris.")
    dedup = set()
    clean = []
    aliases = {}
    for row in raw[1:]:
        if len(row) != len(HEADERS) or row[0] is None or not str(row[0]).strip() or len(str(row[0])) > 128:
            raise ValueError("ID kelompok atau jumlah kolom tidak valid.")
        try:
            features = [None if value in ("", None) else float(value) for value in row[1:5]]
            if not all(v is None or np.isfinite(v) and 0 <= v <= 1 for v in features):
                raise ValueError()
            labels = [float(value) for value in row[5:]]
            if not all(v in (0, 1) for v in labels):
                raise ValueError()
        except (ValueError, TypeError) as exc:
            raise ValueError("Fitur harus dalam rentang 0–1 atau kosong. Label harus 0 atau 1.") from exc
        alias = aliases.setdefault(str(row[0]).strip(), f"group-{len(aliases)+1:03}")
        record = (alias, *features, *map(int,labels))
        if record not in dedup:
            dedup.add(record)
            clean.append(list(record))
    if not clean:
        raise ValueError("Dataset kosong.")
    return clean, len(raw)-1-len(clean)


def circuit(values, qubits=4, depth=1):
    qc = QuantumCircuit(qubits)
    values = np.asarray(values)
    for layer in range(depth):
        for index in range(qubits):
            x = float(values[index % len(values)])
            qc.ry(x, index)
            qc.rz(x*x/(layer+1), index)
        for index in range(qubits-1):
            qc.cz(index, index+1)
        if qubits > 2:
            qc.cz(qubits-1, 0)
    return qc


def states(x, qubits=4, depth=1):
    return np.array([Statevector.from_instruction(circuit(row, qubits, depth)).data for row in x])


def kernel(left, right):
    return np.clip(np.abs(left @ right.conj().T)**2, 0, 1)


def simulate(values, qubits, depth, shots, noise, seed):
    qc = circuit(values, qubits, depth)
    probabilities = Statevector.from_instruction(qc).probabilities()
    noisy_probabilities = (1-noise)*probabilities + noise/len(probabilities)
    counts = np.random.default_rng(seed).multinomial(shots, noisy_probabilities)
    return {"circuit": str(qc.draw(output="text")), "depth": qc.depth(), "gates": dict(qc.count_ops()),
            "distribution": {format(i,f"0{qubits}b"): [float(p), int(c)] for i,(p,c) in enumerate(zip(probabilities,counts))}}


def statistics(rows):
    values = np.array([row[1:] for row in rows], dtype=float)
    return dict(rows=len(rows), groups=len({row[0] for row in rows}),
                missing=dict(zip(FEATURES,np.isnan(values[:,:4]).sum(axis=0).tolist())),
                positives=dict(zip(LABELS,values[:,4:].sum(axis=0).astype(int).tolist())))


def fit(rows, seed=42, qubits=4, depth=1):
    values = np.array([r[1:] for r in rows], dtype=float)
    x, y = values[:,:4], values[:,4:].astype(int)
    groups = np.array([r[0] for r in rows])
    if len(set(groups)) < 15 or len(rows) > 500:
        raise ValueError("Pelatihan memerlukan ≥15 kelompok dan ≤500 baris.")
    remaining, test = next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(x,y,groups))
    local_train, local_val = next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=seed+1)
                                  .split(x[remaining],y[remaining],groups[remaining]))
    train, val = remaining[local_train], remaining[local_val]
    if any(len(np.unique(y[train,i])) < 2 for i in range(4)):
        raise ValueError("Set latihan harus memiliki dua nilai untuk setiap label.")
    imputer = SimpleImputer(strategy="median", keep_empty_features=True).fit(x[train])
    sc = StandardScaler().fit(imputer.transform(x[train]))
    transformed = np.clip(sc.transform(imputer.transform(x)), -2.5, 2.5)*.75
    start = perf_counter()
    representations = states(transformed, qubits, depth)
    statevector_seconds = perf_counter()-start
    start = perf_counter()
    gram = kernel(representations, representations[train])
    kernel_seconds = perf_counter()-start
    exact = {}
    fitted = {}
    times = {}
    for name, factory, inputs in [
        ("Logistik", lambda: LogisticRegression(random_state=seed), transformed),
        ("Random forest", lambda: RandomForestClassifier(n_estimators=100,max_depth=5,random_state=seed), transformed),
        ("SVM RBF", lambda: SVC(probability=True,random_state=seed), transformed),
        ("Kernel kuantum", lambda: SVC(kernel="precomputed",probability=True,random_state=seed), gram),
    ]:
        start = perf_counter()
        models = [factory().fit(inputs[train],y[train,i]) for i in range(4)]
        times[name] = perf_counter()-start
        exact[name] = np.column_stack([model.predict_proba(inputs)[:,1] for model in models])
        fitted[name] = models
    vqc = Variational(qubits)
    start = perf_counter()
    optimizer = vqc.train(representations[train],y[train],seed)
    times["VQC / QNN"] = perf_counter()-start
    exact["VQC / QNN"] = vqc.probabilities(representations,optimizer.x)
    exact["Aturan"] = (imputer.transform(x) >= .65).astype(float)
    times["Aturan"] = 0
    best = max(("Logistik","Random forest","SVM RBF"),
               key=lambda name: f1_score(y[val],exact[name][val]>=.5,average="macro",zero_division=0))
    weights = (0., .25,.5,.75,1.)
    weight = max(weights, key=lambda w:f1_score(y[val], w*exact["Kernel kuantum"][val]+(1-w)*exact[best][val]>=.5,
                                               average="macro",zero_division=0))
    exact["Hibrida 50/50"] = .5*exact["Kernel kuantum"]+.5*exact[best]
    times["Hibrida 50/50"] = times["Kernel kuantum"]+times[best]
    exact["Hibrida tervalidasi"] = weight*exact["Kernel kuantum"]+(1-weight)*exact[best]
    times["Hibrida tervalidasi"] = (times["Hibrida 50/50"] if 0<weight<1
                                    else times["Kernel kuantum"] if weight==1 else times[best])
    rng = np.random.default_rng(seed)
    members = [np.flatnonzero(groups[test]==g) for g in np.unique(groups[test])]
    samples = [np.concatenate([members[i] for i in rng.integers(len(members),size=len(members))])
               for _ in range(300)]
    scores = []
    for name, predictions in exact.items():
        predicted = predictions[test]>=.5
        p,r,f,s = precision_recall_fscore_support(y[test],predicted,zero_division=0)
        interval = np.quantile([f1_score(y[test][idx],predicted[idx],average="macro",zero_division=0)
                                for idx in samples], [.025,.975])
        balanced = (r + ((1-y[test]) * (1-predicted)).sum(axis=0)/np.maximum((1-y[test]).sum(axis=0),1))/2
        scores.append(dict(model=name, accuracy=accuracy_score(y[test],predicted),
                           macro_f1=f1_score(y[test],predicted,average="macro",zero_division=0),
                           macro_f1_ci95=interval.tolist(), mean_label_balanced_accuracy=float(balanced.mean()),
                           weighted_f1=f1_score(y[test],predicted,average="weighted",zero_division=0),
                           fit_seconds=times[name], confusion=multilabel_confusion_matrix(y[test],predicted).tolist(),
                           categories={label:dict(precision=float(p[i]),recall=float(r[i]),f1=float(f[i]),support=int(s[i]))
                                       for i,label in enumerate(LABELS)}))
    example = circuit(transformed[train[0]], qubits, depth)
    digest = hashlib.sha256(json.dumps(rows, separators=(",",":")).encode()).hexdigest()
    options = f"nalarq-engine-2|{digest}|{seed}|{qubits}|{depth}|{sklearn.__version__}|{qiskit.__version__}"
    version = hashlib.sha256(options.encode()).hexdigest()[:12]
    report = dict(seed=seed, dataset_sha256=digest, model_version=version, stats=statistics(rows), scores=scores,
                  statevector_seconds=statevector_seconds, kernel_seconds=kernel_seconds,
                  versions={"qiskit":qiskit.__version__,"scikit-learn":sklearn.__version__,"numpy":np.__version__},
                  split={name:dict(rows=len(idx),groups=len(set(groups[idx]))) for name,idx in
                         [("train",train),("validation",val),("test",test)]},
                  groups={name:sorted(set(groups[idx])) for name,idx in
                          [("train",train),("validation",val),("test",test)]},
                  quantum_weight=weight, classical_model=best, qubits=qubits, depth=depth,
                  circuit_depth=example.depth(), gates=dict(example.count_ops()),
                  circuit=str(example.draw(output="text")),
                  variational={"parameters":optimizer.x.tolist(),"objective":float(optimizer.fun),
                               "iterations":int(optimizer.nit),"converged":bool(optimizer.success),
                               "message":str(optimizer.message),
                               "circuit":str(ansatz_circuit(example.copy(),optimizer.x).draw(output="text"))})
    bundle = dict(imputer=imputer, scaler=sc, classical=fitted[best], quantum=fitted["Kernel kuantum"],
                  train_states=representations[train], variational_parameters=optimizer.x, weight=weight, qubits=qubits, depth=depth, version=version)
    return report, bundle


def inference(bundle, observed):
    base = np.array([np.nan if r is None else r for r in observed], dtype=float)
    inputs = np.vstack([base, *[np.where(np.arange(4)==i, np.nan, base) for i in range(4)]])
    angles = np.clip(bundle["scaler"].transform(bundle["imputer"].transform(inputs)), -2.5, 2.5)*.75
    classic = np.column_stack([m.predict_proba(angles)[:,1] for m in bundle["classical"]])
    w = bundle["weight"]
    probabilities = classic
    if w > 0:
        gram = kernel(states(angles, bundle["qubits"], bundle["depth"]), bundle["train_states"])
        quantum = np.column_stack([m.predict_proba(gram)[:,1] for m in bundle["quantum"]])
        probabilities = (1-w)*classic+w*quantum
    return probabilities[0], (probabilities[0]-probabilities[1:]).T


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--qubits", type=int, choices=(2,4,6,8), default=4)
    parser.add_argument("--depth", type=int, choices=(1,2,3), default=1)
    args = parser.parse_args()
    DATA.parent.mkdir(exist_ok=True)
    MODEL.parent.mkdir(exist_ok=True)
    rows = list(synthetic(args.seed))
    with DATA.open("w",newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADERS)
        writer.writerows(rows)
    report, bundle = fit(rows,args.seed,args.qubits,args.depth)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    joblib.dump(bundle,MODEL,compress=3)
    print(json.dumps(report["scores"],ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
