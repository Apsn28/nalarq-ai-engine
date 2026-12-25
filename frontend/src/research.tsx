import {useState} from "react";
import {Atom,Database,Download,FlaskConical} from "lucide-react";
import {api,json,pct,time,type Dataset,type Report,type Run} from "./api";
import {Caption,Card,Empty,Feedback,Field,useAction,useData} from "./ui";

export function ScoreChart({report}:{report:Report}){
  return <div role="group" aria-label="Perbandingan Macro F1" className="chart">
    {report.scores.map((metric,index)=><div key={metric.model} className="bar-row">
      <span>{metric.model}</span><progress className={index===3||index===4?"quantum":""} max={1} value={metric.macro_f1} aria-label={metric.model}/>
      <strong>{pct(metric.macro_f1)}</strong></div>)}
  </div>;
}

export function OverviewRuns({openLab}:{openLab:()=>void}){
  const runs=useData<Run[]>("/experiments");
  const run=runs.value?.find(row=>row.id===0);
  return <>
    {run&&<div className="metrics">
      <Card><div className="metric-title"><Database size={18}/> Data eksperimen</div><strong>{run.report.stats.rows}</strong><Caption>Baris sintetis</Caption></Card>
      <Card><div className="metric-title"><Atom size={18}/> Konfigurasi kuantum</div><strong>{run.report.qubits}</strong><Caption>Qubit · simulator statevector</Caption></Card>
      <Card><div className="metric-title"><FlaskConical size={18}/> Holdout independen</div><strong>{run.report.split.test.groups}</strong><Caption>Kelompok pada data uji</Caption></Card>
    </div>}
    <Card title="Perbandingan model awal" action={<button className="secondary" onClick={openLab}>Buka laboratorium</button>}>
      <Feedback {...runs}/>{run&&<><Caption>Macro F1 pada data uji sintetis · seed {run.report.seed}</Caption><ScoreChart report={run.report}/></>}
    </Card>
  </>;
}

export function Laboratory(){
  const runs=useData<Run[]>("/experiments");
  const data=useData<Dataset[]>("/datasets");
  const [selected,setSelected]=useState(0);
  const [model,setModel]=useState("");
  const action=useAction();
  const current=runs.value?.find(run=>run.id===selected);
  const report=current?.report;
  const metric=report?.scores.find(row=>row.model===model)||report?.scores[0];
  return <div className="stack">
    <div className="grid lab"><Card title="Konfigurasi eksperimen">
      <form className="stack" onSubmit={e=>{e.preventDefault();const values=new FormData(e.currentTarget);
        void action.run(async()=>{const run=await api<Run>("/experiments",json({seed:Number(values.get("seed")),qubits:Number(values.get("qubits")),
          depth:Number(values.get("depth")),dataset_id:Number(values.get("dataset"))||null}));setSelected(run.id);runs.reload();},"Eksperimen selesai dan laporan disimpan.");
      }}>
        <Field label="Dataset"><select name="dataset"><option value="">Data sintetis bawaan</option>{data.value?.map(d=><option key={d.id} value={d.id}>{d.name} · {d.sha256.slice(0,7)}</option>)}</select></Field>
        <div className="grid two compact"><Field label="Qubit"><select name="qubits" defaultValue="4">{[2,4,6,8].map(v=><option key={v}>{v}</option>)}</select></Field>
          <Field label="Lapisan rangkaian"><select name="depth">{[1,2,3].map(v=><option key={v}>{v}</option>)}</select></Field></div>
        <Field label="Seed"><input name="seed" type="number" defaultValue={42} min={0} max={2147483646} required/></Field>
        <button className="primary" disabled={action.busy}><FlaskConical size={16}/> Latih dan evaluasi</button>
        <Feedback {...action} loading={action.busy} error={action.error||data.error}/>
      </form>
    </Card>
    <Card title="Hasil evaluasi" action={current&&<div className="actions"><a className="secondary" href={"/api/experiments/"+current.id}><Download size={16}/> JSON</a>
      <a className="secondary" href={"/api/experiments/"+current.id+"/model"}><Download size={16}/> Model</a></div>}>
      <Feedback {...runs}/>
      {!!runs.value?.length&&<Field label="Eksperimen"><select value={selected} onChange={e=>{setSelected(Number(e.target.value));setModel("");}}>
        {runs.value.map(run=><option key={run.id} value={run.id}>{run.id&&run.created_at?"Run "+run.id+" · "+time(run.created_at):"Eksperimen awal · sintetis"}</option>)}
      </select></Field>}
      {report&&<><Caption>{report.split.train.rows} baris latih / {report.split.validation.rows} validasi / {report.split.test.rows} uji · {report.qubits} qubit</Caption>
      <ScoreChart report={report}/></>}
    </Card></div>
    {report&&<><Card title="Metrik per model">
      <div className="table-wrap"><table><thead><tr><th>Model</th><th>Akurasi set label</th><th>Macro F1</th><th>Weighted F1</th><th>Fit classifier</th></tr></thead>
        <tbody>{report.scores.map(row=><tr key={row.model}><td>{row.model}</td><td>{pct(row.accuracy)}</td><td>{pct(row.macro_f1)}</td>
          <td>{pct(row.weighted_f1)}</td><td>{row.fit_seconds.toFixed(3)} s</td></tr>)}</tbody></table></div>
      <Caption>Model klasik terpilih di validasi: {report.classical_model}. Bobot kuantum ansambel tervalidasi: {pct(report.quantum_weight)}.</Caption>
      {metric&&<><Field label="Rincian per kategori"><select value={metric.model} onChange={e=>setModel(e.target.value)}>{report.scores.map(row=><option key={row.model}>{row.model}</option>)}</select></Field>
        <div className="table-wrap"><table><thead><tr><th>Kategori</th><th>Presisi</th><th>Recall</th><th>F1</th><th>Positif aktual</th></tr></thead>
          <tbody>{Object.entries(metric.categories).map(([label,m])=><tr key={label}><td>{label}</td><td>{pct(m.precision)}</td><td>{pct(m.recall)}</td><td>{pct(m.f1)}</td><td>{m.support}</td></tr>)}</tbody></table></div></>}
    </Card><Card title={"Rangkaian feature map · kedalaman "+report.circuit_depth}><pre>{report.circuit}</pre>
      <Caption>Statevector {report.statevector_seconds.toFixed(3)} s · Matriks kernel {report.kernel_seconds.toFixed(3)} s</Caption>
      <details className="divider"><summary>Rangkaian terlatih VQC / QNN</summary>
        <Caption>{report.variational.iterations} iterasi · loss {report.variational.objective.toFixed(4)} · {report.variational.converged?"Konvergen":"Kriteria konvergensi belum tercapai"}</Caption>
        <pre>{report.variational.circuit}</pre></details>
    </Card></>}
  </div>;
}

type Simulation = {circuit:string; depth:number; gates:Record<string,number>; distribution:Record<string,[number,number]>};
export function Circuits(){
  const [result,setResult]=useState<Simulation>();
  const [max,setMax]=useState(1024);
  const [showAll,setShowAll]=useState(false);
  const action=useAction();
  const displayed=result?Object.entries(result.distribution).sort((a,b)=>b[1][1]-a[1][1]):[];
  return <div className="grid lab"><Card title="Parameter simulasi">
    <form className="stack" onSubmit={e=>{e.preventDefault();const fields=new FormData(e.currentTarget);
      const read=(key:string)=>Number(fields.get(key));
      const values=[0,1,2,3].map(i=>read("a"+i));
      void action.run(async()=>{setResult(await api("/circuits/simulate",json({qubits:read("qubits"),depth:read("depth"),shots:read("shots"),
        noise:read("noise"),seed:read("seed"),values})));setMax(read("shots"));setShowAll(false);});
    }}>
      <div className="grid two compact">
        <Field label="Qubit"><select name="qubits" defaultValue="4">{[2,4,6,8].map(v=><option key={v}>{v}</option>)}</select></Field>
        <Field label="Lapisan"><select name="depth">{[1,2,3].map(v=><option key={v}>{v}</option>)}</select></Field>
      </div>
      <Field label="Shots"><input type="number" name="shots" defaultValue={1024} min={1} max={10000} required/></Field>
      <Field label="Noise depolarisasi global (0–1)"><input type="number" name="noise" defaultValue={0} step=".01" min={0} max={1} required/></Field>
      <Field label="Seed"><input type="number" name="seed" defaultValue={42} min={0} max={2147483646} required/></Field>
      <div className="grid two compact">{[.4,.8,1.2,1.6].map((val,i)=><Field label={"Sudut "+(i+1)+" (rad)"} key={i}>
        <input type="number" name={"a"+i} defaultValue={val} step="any" min={-3.142} max={3.142} required/></Field>)}</div>
      <button className="primary" disabled={action.busy}><Atom size={17}/> Simulasikan</button><Feedback {...action}/>
    </form>
  </Card><Card title="Pengukuran kuantum">
    {result?<><Caption>Statevector Qiskit · kedalaman {result.depth} · {Object.entries(result.gates).map(([gate,count])=>gate+" "+count).join(" · ")}</Caption>
      <pre>{result.circuit}</pre><div className="table-wrap"><table><thead><tr><th>Keadaan</th><th>P ideal</th><th>Frekuensi shots</th><th>Hitungan</th></tr></thead>
        <tbody>{displayed.slice(0,showAll?displayed.length:12).map(([bits,[p,count]])=><tr key={bits}>
          <td><code>{bits}</code></td><td>{pct(p)}</td><td><progress value={count} max={max} aria-label={"Frekuensi "+bits}/></td><td>{count}</td></tr>)}</tbody></table></div>
      {displayed.length>12&&<button className="secondary" onClick={()=>setShowAll(!showAll)}>{showAll?"Tampilkan 12 keadaan":"Tampilkan semua keadaan"}</button>}
    </>:<Empty>Jalankan simulasi untuk melihat rangkaian dan hasil pengukuran.</Empty>}
  </Card></div>;
}

export function Datasets(){
  const list=useData<Dataset[]>("/datasets");
  const action=useAction();
  return <div className="grid lab"><Card title="Impor dataset">
    <form className="stack" onSubmit={e=>{e.preventDefault();const form=e.currentTarget;const fields=new FormData(form);const file=fields.get("file") as File;
      void action.run(async()=>{
        const kind=file.name.split(".").pop()?.toLowerCase();
        if(!kind||!["csv","xlsx"].includes(kind))throw new Error("Pilih file CSV atau XLSX.");
        const search=new URLSearchParams({name:String(fields.get("name")),provenance:String(fields.get("provenance")),kind});
        await api("/datasets?"+search,{method:"POST",body:file});form.reset();list.reload();
      },"Versi dataset disimpan.");
    }}>
      <Field label="Nama dataset"><input name="name" required maxLength={120}/></Field>
      <Field label="Sumber dan izin penggunaan"><textarea name="provenance" rows={3} required maxLength={240}/></Field>
      <Field label="File CSV atau XLSX"><input name="file" type="file" accept=".csv,.xlsx" required/></Field>
      <Caption>Maksimal 500 baris dan 700 kB. Unggah data penelitian tanpa identitas langsung.</Caption>
      <div className="actions"><button className="primary" disabled={action.busy}>Impor</button><a className="secondary" href="/api/dataset-template"><Download size={16}/> Templat CSV</a></div>
      <Feedback {...action} loading={action.busy}/>
    </form>
  </Card><Card title="Versi dataset">
    <Feedback {...list}/>{list.value?.length===0&&<Empty>Belum ada dataset yang diimpor.</Empty>}
    {list.value?.map(row=><details key={row.id} className="rec"><summary>{row.name} · {row.sha256.slice(0,10)}</summary>
      <p>{row.provenance}</p><p>{row.stats.rows} baris · {row.stats.groups} kelompok · {row.duplicates} duplikat dikeluarkan</p>
      <p>Nilai hilang: {Object.entries(row.stats.missing).map(([k,n])=>k+" "+n).join(" · ")}</p>
      <a className="secondary" href={"/api/datasets/"+row.id}><Download size={16}/> CSV</a></details>)}
  </Card></div>;
}
