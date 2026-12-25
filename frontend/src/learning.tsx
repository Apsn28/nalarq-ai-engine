import {useState,type FormEvent} from "react";
import {ArrowLeft,Check,ClipboardList,FlaskConical,SendHorizonal,Sigma} from "lucide-react";
import {api,features,json,modes,pct,time,type Attempt,type AttemptDetail,type Bench,type Mode,type Question,type Rec,
        type Room,type Solution,type Test,type User} from "./api";
import {Caption,Card,Empty,Feedback,Field,useAction,useData} from "./ui";

export function Mathematics(){
  const [mode,setMode] = useState<Mode>("persamaan");
  const samples = {ekspresi:"3/4 + 1/8",persamaan:"x^2 - 5*x + 6 = 0",turunan:"3*x^2 + 2*x",integral:"6*x^2 + 2*x"};
  const [prompt,setPrompt] = useState(samples.persamaan);
  const [result,setResult] = useState<Solution>();
  const action = useAction();
  return <div className="grid two">
    <Card title="Soal matematika">
      <form className="stack" onSubmit={e=>{e.preventDefault();setResult(undefined);void action.run(async()=>setResult(await api("/maths",json({mode,prompt}))));}}>
        <Field label="Operasi"><select value={mode} onChange={e=>{const next=e.target.value as Mode;setMode(next);setPrompt(samples[next]);setResult(undefined);}}>
          {Object.entries(modes).map(([value,label])=><option key={value} value={value}>{label}</option>)}</select></Field>
        <Field label="Ekspresi matematika"><textarea className="mono" maxLength={160} required rows={4} value={prompt} onChange={e=>setPrompt(e.target.value)}/></Field>
        <Caption>Gunakan x sebagai variabel, * untuk perkalian, dan ^ untuk pangkat.</Caption>
        <button className="primary" disabled={action.busy}><Sigma size={17}/> Selesaikan</button>
        <Feedback {...action} loading={action.busy}/>
      </form>
    </Card>
    <Card title="Penyelesaian">
      {result?<><div className="math-result"><code>{result.answer}</code>{result.verified&&<span className="chip"><Check size={14}/> Terverifikasi</span>}</div>
        <ol className="steps">{result.steps.map((step,i)=><li key={i}>{step}</li>)}</ol></>:<Empty>Masukkan ekspresi untuk melihat langkah penyelesaian.</Empty>}
    </Card>
  </div>;
}

export function Classes({user}:{user:User}){
  const list = useData<Room[]>("/classes");
  const [id,setId] = useState<number>();
  const learners = useData<User[]>(id&&user.role==="guru"?"/classes/"+id+"/students":null);
  const action = useAction();
  return <div className="grid two"><Card title="Daftar kelas"><Feedback {...list}/>
    {list.value?.length===0&&<Empty>Belum ada kelas.</Empty>}
    {list.value?.map(room=><button key={room.id} className="list-row" disabled={user.role==="siswa"} onClick={()=>setId(room.id)}>
      <ClipboardList size={18}/><span><strong>{room.name}</strong><small>{room.academic_period}</small></span></button>)}
    {user.role==="guru"&&<form className="stack divider" onSubmit={e=>{
      e.preventDefault();const form=e.currentTarget;const fields=new FormData(form);
      void action.run(async()=>{await api("/classes",json(Object.fromEntries(fields)));form.reset();list.reload();},"Kelas dibuat.");
    }}><Field label="Nama kelas"><input name="name" maxLength={100} required/></Field>
      <Field label="Semester dan tahun ajaran"><input name="academic_period" maxLength={60} required/></Field>
      <button className="primary" disabled={action.busy}>Buat kelas</button></form>}
    <Feedback {...action}/></Card>
    {user.role==="guru"&&<Card title="Siswa di kelas">{id?<><Feedback {...learners}/>
      {learners.value?.length===0&&<Empty>Belum ada siswa.</Empty>}
      {learners.value?.map(learner=><div key={learner.id} className="data-row">{learner.username}</div>)}
      <form className="stack divider" onSubmit={e=>{e.preventDefault();const form=e.currentTarget;const name=new FormData(form).get("name");
        void action.run(async()=>{await api("/classes/"+id+"/students",json({name}));form.reset();learners.reload();},"Siswa ditambahkan.");
      }}><Field label="Nama pengguna siswa"><input name="name" required maxLength={80}/></Field>
        <button disabled={action.busy} className="primary">Daftarkan siswa</button></form>
    </>:<Empty>Pilih kelas untuk melihat siswanya.</Empty>}</Card>}
  </div>;
}

export function Questions(){
  const [search,setSearch] = useState("");
  const [kind,setKind] = useState("ekspresi");
  const list = useData<Question[]>("/questions?q="+encodeURIComponent(search));
  const action = useAction();
  function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault();const form=e.currentTarget;const data=Object.fromEntries(new FormData(form));
    const options = String(data.options||"").split("\n").map(v=>v.trim()).filter(Boolean);
    void action.run(async()=>{await api("/questions",json({...data,options}));form.reset();setKind("ekspresi");list.reload();},"Soal disimpan.");
  }
  return <div className="grid two"><Card title="Soal tersimpan">
    <Field label="Cari soal"><input value={search} onChange={e=>setSearch(e.target.value)} type="search" placeholder="Cari berdasarkan teks soal"/></Field>
    <Feedback {...list}/>{list.value?.length===0&&<Empty>Soal belum tersedia.</Empty>}
    {list.value?.map(q=><div key={q.id} className="data-row"><span className="chip">{q.topic}</span> {q.prompt}<small>{q.difficulty} · {features[q.feature as keyof typeof features]}</small></div>)}
  </Card><Card title="Tambah soal">
    <form className="stack" onSubmit={submit}>
      <Field label="Pertanyaan"><textarea name="prompt" rows={3} maxLength={1000} required/></Field>
      <div className="grid two compact">
        <Field label="Materi"><input name="topic" maxLength={120} required/></Field>
        <Field label="Kesulitan"><select name="difficulty"><option>Dasar</option><option>Menengah</option><option>Lanjut</option></select></Field>
        <Field label="Indikator"><select name="feature">{Object.entries(features).map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></Field>
        <Field label="Jenis soal"><select name="kind" value={kind} onChange={e=>setKind(e.target.value)}><option value="ekspresi">Jawaban ekspresi</option><option value="opsi">Pilihan ganda</option><option value="uraian">Uraian atau soal cerita</option></select></Field>
      </div>
      {kind==="opsi"&&<Field label="Pilihan (satu per baris)"><textarea name="options" rows={4} required/></Field>}
      <Field label="Kunci jawaban"><input name="key" maxLength={120} required/></Field>
      <Field label="Rubrik penilaian"><textarea name="rubric" maxLength={1000} rows={2} required/></Field>
      <button className="primary" disabled={action.busy}>Simpan soal</button><Feedback {...action}/>
    </form>
  </Card></div>;
}

export function Assessments({user,onHistory}:{user:User;onHistory:()=>void}){
  const list = useData<Test[]>("/assessments");
  const rooms = useData<Room[]>(user.role==="guru"?"/classes":null);
  const bank = useData<Question[]>(user.role==="guru"?"/questions":null);
  const [open,setOpen] = useState<number>();
  const selected = useData<{title:string; questions:Question[]}>(open?"/assessments/"+open:null);
  const action = useAction();
  if(open) return <><button className="ghost" onClick={()=>setOpen(undefined)}><ArrowLeft size={16}/> Kembali</button><Feedback {...selected}/>
    {selected.value&&<Card title={selected.value.title}><form className="stack" onSubmit={e=>{
      e.preventDefault();const fields=new FormData(e.currentTarget);
      const answers=Object.fromEntries(selected.value!.questions.map(q=>[q.id,{value:fields.get("a"+q.id)||"",work:fields.get("w"+q.id)||""}]));
      void action.run(async()=>{await api("/assessments/"+open+"/submit",json({answers}));onHistory();});
    }}>
      {selected.value.questions.map((q,i)=><fieldset key={q.id} className="question">
        <legend>{i+1}. {q.prompt}</legend><Caption>{q.topic} · {q.difficulty}</Caption>
        {user.role==="siswa"&&<>{q.kind==="opsi"?q.options.map(option=><label className="check" key={option}><input type="radio" name={"a"+q.id} value={option}/> {option}</label>):
          <Field label="Jawaban"><input name={"a"+q.id} maxLength={500}/></Field>}
          <Field label="Langkah pengerjaan"><textarea name={"w"+q.id} rows={2} maxLength={1000}/></Field></>}
      </fieldset>)}
      {user.role==="siswa"&&<><Caption>Satu pengiriman per tes. Periksa jawaban sebelum mengirim.</Caption>
        <button className="primary" disabled={action.busy}><SendHorizonal size={16}/> Kirim jawaban</button></>}
      <Feedback {...action}/></form></Card>}</>;
  return <div className="grid two"><Card title="Tes tersedia"><Feedback {...list}/>
    {list.value?.length===0&&<Empty>Belum ada asesmen.</Empty>}
    {list.value?.map(test=><button className="list-row" key={test.id} onClick={()=>setOpen(test.id)}><ClipboardList size={18}/>{test.title}</button>)}</Card>
    {user.role==="guru"&&<Card title="Buat tes"><Feedback error={rooms.error||bank.error}/>
      <form className="stack" onSubmit={e=>{e.preventDefault();const form=e.currentTarget;const fields=new FormData(form);
        const question_ids=fields.getAll("questions").map(Number);
        void action.run(async()=>{await api("/assessments",json({title:fields.get("title"),class_id:Number(fields.get("class_id")),question_ids}));form.reset();list.reload();},"Tes ditugaskan.");
      }}>
        <Field label="Judul tes"><input name="title" required maxLength={120}/></Field>
        <Field label="Kelas"><select name="class_id" required defaultValue=""><option value="" disabled>Pilih kelas</option>{rooms.value?.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
        <fieldset className="select-list"><legend>Butir asesmen</legend>
          {bank.value?.map(q=><label className="check" key={q.id}><input type="checkbox" name="questions" value={q.id}/>{q.prompt}</label>)}
        </fieldset>
        <button className="primary" disabled={action.busy||!bank.value?.length||!rooms.value?.length}>Tugaskan tes</button>
        <Feedback {...action}/>
      </form>
    </Card>}
  </div>;
}

function Recommendations({items}:{items:Rec[]}){
  return items.length?<div className="stack">{items.map(item=><div className="rec" key={item.category}><span className="chip">{item.category} · {item.priority}</span>
    <h3>{item.goal}</h3><p>{item.reason}</p><p>Materi: {item.topics.join(", ")}.</p><p>Indikator keberhasilan: {item.success}</p></div>)}</div>
    :<Empty>Belum ada rekomendasi otomatis.</Empty>;
}

export function History({user}:{user:User}){
  const [open,setOpen] = useState<number>();
  const list=useData<Attempt[]>("/attempts");
  const detail=useData<AttemptDetail>(open?"/attempts/"+open:null);
  const action=useAction();
  const assessment=detail.value;
  const diagnosis=assessment?.diagnosis;
  if(open) return <div className="stack"><button className="ghost" onClick={()=>setOpen(undefined)}><ArrowLeft size={16}/> Daftar pengerjaan</button>
    <Feedback {...detail}/><Feedback {...action} loading={action.busy}/>
    {diagnosis&&<><Card title="Indikasi kesulitan" action={<span className="chip">Model {diagnosis.model_version}</span>}>
      <div className="chips">{diagnosis.categories.map(c=><span key={c} className="chip">{c}</span>)}</div>
      <Caption>Prediksi awal berbasis data sintetis. Butuh minimal dua butir dinilai pada masing-masing dari tiga indikator.</Caption>
      <div className="table-wrap"><table><thead><tr><th>Indikator</th><th>Salah / Dinilai</th><th>Rasio</th><th>Materi</th><th>Butir salah</th></tr></thead>
        <tbody>{Object.entries(diagnosis.evidence).map(([k,e])=><tr key={k}><td>{features[k as keyof typeof features]}</td><td>{e.salah} / {e.dinilai}</td>
          <td>{e.rasio==null?"—":pct(e.rasio)}</td><td>{e.materi.join(", ")||"—"}</td><td>{e.butir_salah.join(", ")||"—"}</td></tr>)}</tbody></table></div>
      {Object.keys(diagnosis.sensitivity).length>0&&<details className="divider"><summary>Sensitivitas model terhadap bukti</summary>
        <Caption>Selisih skor model saat satu fitur diganti median data latih. Angka ini mengukur sensitivitas model.</Caption>
        {Object.entries(diagnosis.sensitivity).map(([label,deltas])=><p key={label}>{label} · {Object.entries(deltas).map(([k,v])=>features[k as keyof typeof features]+" "+(v>=0?"+":"")+v.toFixed(3)).join(" · ")}</p>)}
      </details>}
    </Card><Card title="Rekomendasi pembelajaran"><Recommendations items={diagnosis.recommendations}/></Card>
    <Card title="Jawaban dan penilaian"><div className="stack">{assessment.answers?.map(answer=><details className="rec" key={answer.id}>
      <summary>{answer.prompt} · {answer.correct==null?"Menunggu penilaian":answer.correct?"Benar":"Salah"}</summary>
      <p>Jawaban: {answer.value||"Kosong"}</p><p>Langkah: {answer.work||"Kosong"}</p><p>Kunci: {answer.key}</p><p>Rubrik: {answer.rubric}</p>
      <div className="actions"><button className="secondary" disabled={action.busy} onClick={()=>void action.run(async()=>{await api("/attempts/"+open+"/grade/"+answer.id,json({correct:true}));detail.reload();},"Penilaian disimpan.")}>Tandai benar</button>
      <button className="secondary" disabled={action.busy} onClick={()=>void action.run(async()=>{await api("/attempts/"+open+"/grade/"+answer.id,json({correct:false}));detail.reload();},"Penilaian disimpan.")}>Tandai salah</button></div>
    </details>)}</div></Card></>}
    {assessment&&<Card title="Telaah guru">
      {assessment.review?<div className="rec"><span className="chip">{assessment.review.decision}</span><p>{assessment.review.note}</p></div>:<Empty>Belum ditelaah.</Empty>}
      {user.role==="guru"&&<form className="stack divider" onSubmit={e=>{e.preventDefault();const form=e.currentTarget;
        void action.run(async()=>{await api("/attempts/"+open+"/review",json(Object.fromEntries(new FormData(form))));form.reset();detail.reload();},"Telaah disimpan.");
      }}><Field label="Keputusan"><select name="decision"><option value="disetujui">Setujui dan bagikan rekomendasi</option><option value="direvisi">Bagikan catatan revisi</option><option value="ditolak">Tolak rekomendasi</option></select></Field>
        <Field label="Catatan untuk siswa"><textarea name="note" required rows={3} maxLength={1000}/></Field><button className="primary" disabled={action.busy}>Simpan telaah</button></form>}
    </Card>}
    {assessment?.recommendations&&<Card title="Latihan yang disetujui"><Recommendations items={assessment.recommendations}/></Card>}
  </div>;
  return <Card title="Riwayat pengerjaan"><Feedback {...list}/>
    {list.value?.length===0&&<Empty>Belum ada pengiriman asesmen.</Empty>}
    {list.value?.map(a=><button className="list-row" key={a.id} onClick={()=>setOpen(a.id)}><ClipboardList size={18}/>
      <span><strong>{a.title}</strong><small>{a.student} · {time(a.created_at)}</small></span></button>)}
  </Card>;
}

export function Barriers({user}:{user:User}){
  const rooms=useData<Room[]>("/classes");
  const [id,setId]=useState("");
  const students=useData<User[]>(id&&user.role==="guru"?"/classes/"+id+"/students":null);
  const reports=useData<{id:number;student_id:number;source:string;values:Record<string,number>}[]>(id?"/classes/"+id+"/barriers":null);
  const names={akses:"Akses sumber belajar",waktu:"Waktu belajar",konsentrasi:"Konsentrasi",prasyarat:"Materi prasyarat"};
  const action=useAction();
  const groups = ["laporan_siswa","observasi_guru"];
  return <div className="grid two"><Card title={user.role==="guru"?"Observasi guru":"Laporan siswa"}>
    <Field label="Kelas"><select value={id} onChange={e=>setId(e.target.value)}><option value="">Pilih kelas</option>{rooms.value?.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select></Field>
    <Feedback {...rooms}/>{id&&<form className="stack divider" onSubmit={e=>{e.preventDefault();const form=e.currentTarget;const values=new FormData(form);
      const ratings=Object.fromEntries(Object.keys(names).map(k=>[k,Number(values.get(k))]));
      void action.run(async()=>{await api("/classes/"+id+"/barriers",json({student_id:Number(values.get("student_id"))||null,values:ratings}));reports.reload();},"Respons disimpan.");
    }}>
      {user.role==="guru"&&<Field label="Siswa"><select name="student_id" required defaultValue=""><option value="" disabled>Pilih siswa</option>{students.value?.map(s=><option key={s.id} value={s.id}>{s.username}</option>)}</select></Field>}
      <Caption>Seberapa besar hambatan pada tiap faktor? 1 berarti sangat rendah dan 5 berarti sangat tinggi.</Caption>
      {Object.entries(names).map(([k,n])=><Field key={k} label={n}><select name={k} required defaultValue=""><option value="" disabled>Pilih skor</option>{[1,2,3,4,5].map(v=><option key={v}>{v}</option>)}</select></Field>)}
      <button className="primary" disabled={action.busy}>Simpan respons</button><Feedback {...action} error={students.error||action.error}/>
    </form>}
  </Card><Card title="Ringkasan deskriptif"><Feedback {...reports}/>
    {(!id||reports.value?.length===0)&&<Empty>Pilih kelas dengan respons yang tersimpan.</Empty>}
    {groups.map(source=>{
      const rows=reports.value?.filter(r=>r.source===source)||[];
      return rows.length>0&&<div className="rec" key={source}><h3>{source==="laporan_siswa"?"Laporan siswa":"Observasi guru"} · {rows.length} respons</h3>
        {Object.entries(names).map(([k,label])=>{const mean=rows.reduce((sum,row)=>sum+row.values[k],0)/rows.length;
          return <div className="bar-row" key={k}><span>{label}</span><progress max={5} value={mean}/><strong>{mean.toFixed(1)}</strong></div>;})}
      </div>;
    })}<Caption>Rata-rata dihitung dari respons yang tampil, maksimal 100 terbaru. Skor menggambarkan penilaian responden.</Caption>
  </Card></div>;
}

export function Benchmark(){
  const list=useData<{id:number;graded:boolean;created_at:string}[]>("/benchmarks");
  const [open,setOpen]=useState<number>();
  const detail=useData<Bench>(open?"/benchmarks/"+open:null);
  const action=useAction();
  const [raw,setRaw]=useState("");
  return <div className="stack">
    <div className="grid two"><Card title="Jalankan 30 soal">
      <form className="stack" onSubmit={e=>{e.preventDefault();void action.run(async()=>{
        const items=raw.trim().split(/\r?\n/).map(line=>{const separator=line.indexOf("|");return {mode:line.slice(0,separator).trim(),prompt:line.slice(separator+1).trim()};});
        if(items.length!==30||items.some(item=>!Object.hasOwn(modes,item.mode)||!item.prompt)) throw new Error("Masukkan tepat 30 baris berformat mode | soal.");
        const run=await api<Bench>("/benchmarks",json({items}));setOpen(run.id);list.reload();
      },"Jawaban mesin sudah disimpan.");}}>
        <Field label="Pernyataan soal"><textarea value={raw} onChange={e=>setRaw(e.target.value)} required rows={7} maxLength={6200} placeholder="persamaan | x^2-5*x+6=0"/></Field>
        <Caption>Satu soal per baris. Mode: ekspresi, persamaan, turunan, atau integral. Kunci dimasukkan setelah jawaban mesin tersimpan.</Caption>
        <button className="primary" disabled={action.busy}><FlaskConical size={17}/> Jalankan benchmark</button><Feedback {...action} loading={action.busy}/>
      </form>
    </Card><Card title="Riwayat benchmark"><Feedback {...list}/>
      {list.value?.length===0&&<Empty>Belum ada benchmark.</Empty>}
      {list.value?.map(b=><button className="list-row" key={b.id} onClick={()=>setOpen(b.id)}>Benchmark {b.id} · {b.graded?"Dinilai":"Menunggu kunci"}</button>)}
    </Card></div>
    <Feedback {...detail}/>
    {detail.value&&<Card title={"Benchmark "+detail.value.id} key={detail.value.id}>
      {detail.value.report&&<div className="math-result"><strong>{detail.value.report.correct}/30 jawaban benar</strong><span>{detail.value.report.unsupported} di luar cakupan · {detail.value.report.step_score}/60 nilai langkah</span></div>}
      <form className="stack" onSubmit={e=>{e.preventDefault();const values=new FormData(e.currentTarget);
        const items=detail.value!.predictions.map((_,i)=>({expected:values.get("key"+i),rubric:values.get("rubric"+i),
          step_score:Number(values.get("step"+i)),notes:values.get("notes"+i)}));
        void action.run(async()=>{await api("/benchmarks/"+open+"/compare",json({items}));list.reload();detail.reload();},"Laporan benchmark disimpan.");
      }}>
        {detail.value.predictions.map((p,i)=><details className="rec" key={i} open={!detail.value!.report}>
          <summary>{i+1}. {p.prompt}</summary><p><code>{p.answer||p.unsupported}</code> · {(p.seconds*1000).toFixed(1)} ms</p>
          <ol>{p.steps.map((step,n)=><li key={n}>{step}</li>)}</ol>
          {detail.value!.report?<p>{detail.value!.report.details[i].correct?"Benar":"Salah"} · {detail.value!.report.details[i].notes}</p>:
          <div className="grid two compact"><Field label="Kunci"><input name={"key"+i} maxLength={160} required/></Field>
            <Field label="Rubrik"><input name={"rubric"+i} maxLength={1000} required/></Field>
            <Field label="Nilai langkah"><select name={"step"+i}><option>0</option><option>1</option><option>2</option></select></Field>
            <Field label="Catatan penilaian"><input name={"notes"+i} maxLength={120} required/></Field></div>}
        </details>)}
        {!detail.value.report&&<button className="primary" disabled={action.busy}>Bandingkan dengan kunci</button>}
      </form>
    </Card>}
  </div>;
}
