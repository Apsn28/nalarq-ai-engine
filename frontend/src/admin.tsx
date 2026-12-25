import {useState} from "react";
import {api,json,time,type User} from "./api";
import {Card,Empty,Feedback,Field,useAction,useData} from "./ui";

export function Administration(){
  const schools=useData<{id:number;name:string}[]>("/schools");
  const [page,setPage]=useState(1);
  const [search,setSearch]=useState("");
  const [role,setRole]=useState("siswa");
  const accounts=useData<{items:User[];more:boolean}>("/accounts?page="+page+"&q="+encodeURIComponent(search));
  const schoolAction=useAction();const userAction=useAction();
  return <div className="stack"><div className="grid two">
    <Card title="Sekolah"><Feedback {...schools}/>
      {schools.value?.length===0&&<Empty>Belum ada sekolah.</Empty>}{schools.value?.map(s=><div key={s.id} className="data-row">{s.name}</div>)}
      <form className="stack divider" onSubmit={e=>{e.preventDefault();const form=e.currentTarget;
        void schoolAction.run(async()=>{await api("/schools",json(Object.fromEntries(new FormData(form))));form.reset();schools.reload();},"Sekolah dibuat.");
      }}><Field label="Nama sekolah"><input name="name" required maxLength={120}/></Field>
        <button className="primary" disabled={schoolAction.busy}>Tambah sekolah</button><Feedback {...schoolAction}/></form>
    </Card>
    <Card title="Buat akun">
      <form className="stack" onSubmit={e=>{e.preventDefault();const form=e.currentTarget;const data=Object.fromEntries(new FormData(form));
        void userAction.run(async()=>{await api("/accounts",json({...data,school_id:Number(data.school_id)||null}));form.reset();setRole("siswa");accounts.reload();},"Akun dibuat.");
      }}>
        <Field label="Nama pengguna"><input name="username" required autoComplete="off" minLength={3} maxLength={80}/></Field>
        <Field label="Kata sandi awal"><input name="password" type="password" autoComplete="new-password" required minLength={12} maxLength={128}/></Field>
        <Field label="Peran"><select name="role" value={role} onChange={e=>setRole(e.target.value)}>
          {["siswa","guru","peneliti","admin"].map(r=><option key={r}>{r}</option>)}</select></Field>
        {["guru","siswa"].includes(role)&&<Field label="Sekolah"><select name="school_id" defaultValue="" required><option disabled value="">Pilih sekolah</option>
          {schools.value?.map(s=><option value={s.id} key={s.id}>{s.name}</option>)}</select></Field>}
        <button className="primary" disabled={userAction.busy}>Buat akun</button><Feedback {...userAction}/>
      </form>
    </Card>
  </div><Card title="Daftar akun">
    <Field label="Cari nama pengguna"><input type="search" value={search} onChange={e=>{setSearch(e.target.value);setPage(1);}}/></Field>
    <Feedback {...accounts}/>{accounts.value?.items.length===0&&<Empty>Akun tidak ditemukan.</Empty>}
    {!!accounts.value?.items.length&&<div className="table-wrap"><table><thead><tr><th>Pengguna</th><th>Peran</th><th>Sekolah</th></tr></thead>
      <tbody>{accounts.value.items.map(u=><tr key={u.id}><td>{u.username}</td><td>{u.role}</td><td>{schools.value?.find(s=>s.id===u.school_id)?.name||"—"}</td></tr>)}</tbody>
     </table></div>}
    <div className="actions"><button className="secondary" disabled={page===1} onClick={()=>setPage(page-1)}>Sebelumnya</button><span>Halaman {page}</span>
      <button className="secondary" disabled={!accounts.value?.more} onClick={()=>setPage(page+1)}>Berikutnya</button></div>
  </Card></div>;
}

export function Audit(){
  const records=useData<{id:number; actor_id:number|null;action:string;resource:string;created_at:string}[]>("/audit");
  return <Card title="50 aktivitas terakhir"><Feedback {...records}/>{records.value?.length===0&&<Empty>Belum ada aktivitas.</Empty>}
    {!!records.value?.length&&<div className="table-wrap"><table><thead><tr><th>Waktu</th><th>Pengguna</th><th>Aksi</th><th>Objek</th></tr></thead>
      <tbody>{records.value.map(row=><tr key={row.id}><td>{time(row.created_at)}</td><td>{row.actor_id||"—"}</td><td>{row.action}</td><td>{row.resource}</td></tr>)}</tbody></table></div>}
  </Card>;
}
