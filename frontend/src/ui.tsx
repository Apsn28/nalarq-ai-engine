import {useEffect,useState,type PropsWithChildren,type ReactNode} from "react";
import {api} from "./api";
import {Atom,Box,LoaderCircle} from "lucide-react";

export function useData<T>(path:string|null) {
  const [value,setValue] = useState<T>();
  const [error,setError] = useState("");
  const [revision,setRevision] = useState(0);
  useEffect(()=>{
    const controller = new AbortController();
    setValue(undefined); setError("");
    if (path) api<T>(path,{signal:controller.signal}).then(value=>{
      if (!controller.signal.aborted) setValue(value);
    }).catch(e=>{if (!controller.signal.aborted) setError(e.message);});
    return ()=>controller.abort();
  },[path,revision]);
  return {value,error,reload:()=>setRevision(revision+1),loading:!!path && value===undefined && !error};
}
export function useAction(){
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  const [notice,setNotice] = useState("");
  async function run(fn:()=>Promise<unknown>,message=""){
    setBusy(true);setError("");setNotice("");
    try {await fn();setNotice(message);} catch(e){setError((e as Error).message);}
    finally {setBusy(false);}
  }
  return {busy,error,notice,run};
}
export function Feedback({error,notice,loading}:{error?:string;notice?:string;loading?:boolean}) {
  return <>{error && <p className="alert error" role="alert">{error}</p>}{notice && <p className="alert good" role="status">{notice}</p>}
    {loading && <p role="status" className="muted inline"><LoaderCircle className="spin" size={17}/> Memuat…</p>}</>;
}
export function Card({children,title,action,className=""}:PropsWithChildren<{title?:string;action?:ReactNode;className?:string}>) {
  return <section className={"card "+className}>{(title||action) && <div className="card-head">{title&&<h2>{title}</h2>}{action}</div>}{children}</section>;
}
export function Caption({children}:PropsWithChildren){return <p className="muted caption">{children}</p>}
export function Empty({children}:PropsWithChildren){return <div className="empty"><Box size={22}/><p>{children}</p></div>}
export function Field({label,children}:PropsWithChildren<{label:string}>){return <label className="field"><span>{label}</span>{children}</label>}
export function Brand(){return <div className="brand"><span className="brandmark"><Atom size={23}/></span><span>Nalar<span>Q</span><small>EDUCATIONAL INTELLIGENCE</small></span></div>}
export function Orbit(){
  return <div className="orbit-art" aria-hidden="true"><div className="orbit a"/><div className="orbit b"/><div className="orbit c"/>
    <div className="orbit d"/><div className="nucleus"/><i/><i/><i/><i/></div>;
}
