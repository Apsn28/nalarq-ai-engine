import {useEffect,useState,type ComponentType} from "react";
import {createRoot} from "react-dom/client";
import {Activity,Atom,BookOpen,Building2,ChevronRight,ClipboardList,Database,FlaskConical,GraduationCap,LayoutDashboard,
        LogOut,Menu,Moon,ShieldCheck,Sigma,Sun,Users,X} from "lucide-react";

import {Administration,Audit} from "./admin";
import {Assessments,Barriers,Benchmark,Classes,History,Mathematics,Questions} from "./learning";
import {Circuits,Datasets,Laboratory,OverviewRuns} from "./research";
import {api,json,type User} from "./api";
import {Brand,Caption,Card,Feedback,Field,Orbit,useAction,useData} from "./ui";
import "./style.css";

type Icon = ComponentType<{size?:number;strokeWidth?:number}>;
type Section = "home"|"maths"|"assess"|"history"|"classes"|"questions"|"barriers"|"bench"|"lab"|"circuits"|"datasets"|"admin"|"audit"|"help";
type Link = {key:Section; label:string; summary:string; icon:Icon};
const links:Record<Section,Link> = {
  home:{key:"home",label:"Ringkasan",summary:"Aktivitas dan pintasan ruang kerja Anda.",icon:LayoutDashboard},
  maths:{key:"maths",label:"Ruang matematika",summary:"Hitung, pelajari langkah, dan verifikasi hasil secara simbolik.",icon:Sigma},
  assess:{key:"assess",label:"Asesmen diagnostik",summary:"Tes matematika dengan bukti pada empat indikator pembelajaran.",icon:ClipboardList},
  history:{key:"history",label:"Riwayat & telaah",summary:"Pengerjaan asesmen, telaah guru, dan rekomendasi pembelajaran.",icon:Activity},
  classes:{key:"classes",label:"Kelas",summary:"Kelas, periode ajaran, dan keanggotaan siswa.",icon:Users},
  questions:{key:"questions",label:"Bank soal",summary:"Kelola butir asesmen, indikator, kunci jawaban, dan rubrik.",icon:BookOpen},
  barriers:{key:"barriers",label:"Faktor penghambat",summary:"Catat laporan siswa dan observasi guru tentang hambatan belajar.",icon:Activity},
  bench:{key:"bench",label:"Benchmark 30 soal",summary:"Uji mesin matematika dengan jawaban yang disimpan sebelum kunci diterima.",icon:FlaskConical},
  lab:{key:"lab",label:"Eksperimen model",summary:"Latih dan bandingkan model klasik, kernel kuantum, dan ansambel hibrida.",icon:FlaskConical},
  circuits:{key:"circuits",label:"Simulator kuantum",summary:"Jelajahi rangkaian feature map, distribusi pengukuran, dan noise.",icon:Atom},
  datasets:{key:"datasets",label:"Dataset",summary:"Impor, periksa, dan ekspor versi dataset penelitian.",icon:Database},
  admin:{key:"admin",label:"Sekolah & akun",summary:"Kelola sekolah dan buat akun dengan peran yang sesuai.",icon:Building2},
  audit:{key:"audit",label:"Log audit",summary:"Tinjau perubahan dan aktivitas akun terbaru.",icon:ShieldCheck},
  help:{key:"help",label:"Bantuan",summary:"Cara menggunakan ruang kerja dan cakupan sistem.",icon:BookOpen},
};
const roleLabels={admin:"Administrator",peneliti:"Peneliti",guru:"Guru",siswa:"Siswa"};
const sections:Record<User["role"],Section[]> = {
  admin:["admin","audit"],peneliti:["lab","circuits","datasets"],guru:["classes","questions","assess","history","barriers","bench"],
  siswa:["classes","assess","history","barriers"],
};
const greetings = {
  admin:["Kelola ruang kerja","Buat sekolah dan akun untuk menjalankan asesmen dan penelitian lokal."],
  peneliti:["Laboratorium penelitian","Bandingkan model klasik, kuantum, dan hibrida pada pembagian data yang sama."],
  guru:["Ruang kerja guru","Susun asesmen, telaah bukti kesulitan, dan tentukan tindak lanjut siswa."],
  siswa:["Ruang belajar matematika","Kerjakan asesmen dan lihat catatan latihan yang dibagikan guru."],
};

function Login({onUser}:{onUser:(user:User)=>void}){
  const action=useAction();
  return <div className="welcome">
    <header className="welcome-top"><Brand/><span className="chip">NalarQ V1.0</span></header>
    <main className="welcome-body">
      <div className="welcome-hero"><Orbit/><span className="hero-label"><span/> Platform riset pendidikan</span>
        <h1>Analisis pembelajaran<br/>matematika SMA</h1>
        <p>Asesmen, telaah guru, dan eksperimen pembelajaran mesin klasik serta kuantum dalam satu ruang kerja.</p>
        <div className="welcome-tags"><span><GraduationCap size={18}/> Asesmen diagnostik</span><span><Atom size={18}/> Simulator kuantum</span></div>
      </div>
      <Card className="login-card" title="Masuk ke NalarQ">
        <Caption>Gunakan akun lokal yang dibuat saat instalasi atau diberikan administrator.</Caption>
        <form className="stack" onSubmit={e=>{e.preventDefault();const credentials=Object.fromEntries(new FormData(e.currentTarget));
          void action.run(async()=>onUser(await api("/login",json(credentials))));
        }}><Field label="Nama pengguna"><input name="username" autoComplete="username" required maxLength={80}/></Field>
          <Field label="Kata sandi"><input name="password" autoComplete="current-password" type="password" required maxLength={128}/></Field>
          <button className="primary" disabled={action.busy}>Masuk</button><Feedback {...action} loading={action.busy}/>
        </form>
      </Card>
    </main>
    <footer className="welcome-footer"><span>NalarQ</span><span>Hybrid Quantum-Classical Machine Learning</span></footer>
  </div>;
}

function Dashboard({user,navigate}:{user:User;navigate:(page:Section)=>void}){
  const [title,description] = greetings[user.role];
  const testCount=useData<unknown[]>(["guru","siswa"].includes(user.role)?"/assessments":null);
  const attemptCount=useData<unknown[]>(["guru","siswa"].includes(user.role)?"/attempts":null);
  const classCount=useData<unknown[]>(["guru","siswa"].includes(user.role)?"/classes":null);
  const counts:[string,unknown[]|undefined,Icon][] = [["Kelas",classCount.value,Users],["Asesmen tersedia",testCount.value,ClipboardList],["Pengerjaan terbaru",attemptCount.value,Activity]];
  return <div className="stack dash">
    <section className="hero"><Orbit/><span className="hero-label"><span/> {roleLabels[user.role]}</span>
      <h2>{title}</h2><p>{description}</p>
      <button onClick={()=>navigate(sections[user.role][0])} className="hero-button">
        Buka {links[sections[user.role][0]].label.toLowerCase()} <ChevronRight size={17}/></button>
    </section>
    {user.role==="peneliti"?<OverviewRuns openLab={()=>navigate("lab")}/>:<>
      {["guru","siswa"].includes(user.role)&&<div className="metrics">
        {counts.map(([name,value,Icon])=><Card key={name}><div className="metric-title"><Icon size={18}/>{name}</div><strong>{value?.length??"—"}</strong></Card>)}
      </div>}
      <Feedback error={testCount.error||attemptCount.error||classCount.error}/>
      <Card title="Pintasan ruang kerja">
        <div className="grid two compact">{[...sections[user.role],"maths" as const].map(key=>{
          const {icon:Icon,label,summary}=links[key];
          return <button className="quick-link" key={key} onClick={()=>navigate(key)}><span className="quick-icon"><Icon size={20}/></span>
            <span><strong>{label}</strong><small>{summary}</small></span><ChevronRight size={17}/></button>;
        })}</div>
      </Card>
    </>}
  </div>;
}

function Help({user}:{user:User}){
  const workflow={
    admin:"Buat sekolah, lalu buat akun guru dan siswa dengan sekolah yang sama. Peneliti memiliki ruang dataset tersendiri.",
    guru:"Buat kelas dan daftarkan siswa, isi bank soal, lalu tugaskan asesmen. Buka riwayat untuk menilai uraian dan menelaah rekomendasi.",
    siswa:"Buka Asesmen diagnostik untuk menjawab tes. Lihat telaah guru dan latihan yang disetujui di Riwayat & telaah.",
    peneliti:"Unduh templat CSV, tinjau struktur fitur, lalu pilih dataset dan konfigurasi rangkaian di Eksperimen model.",
  };
  return <div className="grid two"><Card title="Alur penggunaan"><p>{workflow[user.role]}</p></Card>
    <Card title="Batas cakupan"><p>Mesin matematika menerima ekspresi terstruktur. Diagnosis menggunakan model dari data sintetis dan memerlukan telaah guru.</p>
      <p>Simulator menjalankan rangkaian dengan Qiskit pada komputer klasik. Hasil penelitian berlaku pada dataset dan konfigurasi yang dipakai.</p></Card>
  </div>;
}

function App(){
  const [user,setUser]=useState<User|null>();
  const [section,setSection]=useState<Section>("home");
  const [drawer,setDrawer]=useState(false);
  const [dark,setDark]=useState(()=>localStorage.getItem("nalarq-theme")==="dark");
  const [sessionError,setSessionError]=useState("");
  const action=useAction();
  useEffect(()=>{void api<User>("/me").then(setUser).catch(()=>setUser(null));},[]);
  useEffect(()=>{
    document.documentElement.dataset.theme=dark?"dark":"light";
    localStorage.setItem("nalarq-theme",dark?"dark":"light");
  },[dark]);
  const menu=user?["home","maths",...sections[user.role],"help"] as Section[]:[];
  function navigate(page:Section){
    window.location.hash=page;
    setSection(page);setDrawer(false);window.scrollTo(0,0);
  }
  useEffect(()=>{
    if (!user) return;
    const fromHash=()=>{
      const page=window.location.hash.slice(1) as Section;
      setSection(["home","maths","help",...sections[user.role]].includes(page)?page:"home");
    };
    fromHash();
    window.addEventListener("hashchange",fromHash);
    return ()=>window.removeEventListener("hashchange",fromHash);
  },[user]);
  if (user===undefined) return <main className="splash"><Brand/><Feedback loading/></main>;
  if (!user) return <Login onUser={account=>{window.location.hash="home";setSection("home");setUser(account);}}/>;
  const Current = {
    home:<Dashboard user={user} navigate={navigate}/>, maths:<Mathematics/>, classes:<Classes user={user}/>, questions:<Questions/>,
    assess:<Assessments user={user} onHistory={()=>navigate("history")}/>, history:<History user={user}/>, barriers:<Barriers user={user}/>,
    bench:<Benchmark/>, lab:<Laboratory/>, circuits:<Circuits/>, datasets:<Datasets/>, admin:<Administration/>, audit:<Audit/>, help:<Help user={user}/>,
  }[section];
  return <div className="frame">
    {drawer&&<button className="overlay" aria-label="Tutup navigasi" onClick={()=>setDrawer(false)}/>}
    <aside className={"sidebar"+(drawer?" open":"")}>
      <button className="brand-home" onClick={()=>navigate("home")} aria-label="Beranda NalarQ"><Brand/></button>
      <nav aria-label="Navigasi utama">
        <p className="nav-title">Ruang kerja</p>
        {menu.filter(page=>page!=="help").map(page=>{
          const {icon:Icon,label}=links[page];
          return <button key={page} onClick={()=>navigate(page)} aria-current={section===page?"page":undefined} className={"nav-item"+(section===page?" active":"")}>
            <Icon size={19} strokeWidth={1.8}/><span>{label}</span></button>;
        })}
      </nav>
      <div className="sidebar-foot"><button className={"nav-item"+(section==="help"?" active":"")} onClick={()=>navigate("help")}><BookOpen size={18}/> Bantuan</button><span>NalarQ V1.0 · lokal</span></div>
    </aside>
    <div className="shell"><header className="topbar">
      <div className="inline"><button className="icon-button menu-toggle" aria-label={drawer?"Tutup menu":"Buka menu"} onClick={()=>setDrawer(!drawer)}>{drawer?<X size={21}/>:<Menu size={21}/>}</button>
        <span className="crumb">Ruang kerja <ChevronRight size={14}/> <b>{links[section].label}</b></span></div>
      <div className="inline"><button className="icon-button" aria-label={dark?"Mode terang":"Mode gelap"} onClick={()=>setDark(!dark)}>{dark?<Sun size={18}/>:<Moon size={18}/>}</button>
        <span className="avatar" aria-hidden="true">{user.username.slice(0,1).toUpperCase()}</span>
        <span className="account"><strong>{user.username}</strong><small>{roleLabels[user.role]}</small></span>
        <button className="icon-button" aria-label="Keluar" disabled={action.busy} onClick={()=>void action.run(async()=>{
          try {await api("/logout",json({}));setUser(null);setSessionError("");}
          catch(e){setSessionError((e as Error).message);}
        })}><LogOut size={18}/></button>
      </div>
    </header>
    <main className="main" id="main"><div className="page-heading"><div><h1>{links[section].label}</h1><p>{links[section].summary}</p></div></div>
      <Feedback error={sessionError}/><div key={section}>{Current}</div>
    </main>
    </div>
  </div>;
}

createRoot(document.getElementById("root")!).render(<App/>);
