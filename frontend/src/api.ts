export type User = {id:number; username:string; role:"admin"|"peneliti"|"guru"|"siswa"; school_id:number|null};
export type Room = {id:number; name:string; academic_period:string};
export type Test = {id:number; title:string; class_id:number};
export type Question = {id:number; prompt:string; topic:string; kind:string; options:string[]; difficulty:string; feature:string};
export type Attempt = {id:number; title:string; student:string; created_at:string};
export type Mode = "ekspresi"|"persamaan"|"turunan"|"integral";
export type Solution = {answer:string; steps:string[]; verified:boolean; unsupported?:string};
export type Metric = {model:string; accuracy:number; macro_f1:number; weighted_f1:number; fit_seconds:number;
  categories:Record<string,{precision:number;recall:number;f1:number;support:number}>};
export type Report = {seed:number; stats:{rows:number;groups:number}; qubits:number; depth:number;
  circuit_depth:number; quantum_weight:number; classical_model:string; scores:Metric[]; circuit:string;
  split:Record<string,{rows:number;groups:number}>; variational:{objective:number;iterations:number;converged:boolean;circuit:string};
  statevector_seconds:number; kernel_seconds:number;};
export type Run = {id:number; report:Report; created_at:string|null};
export type Dataset = {id:number; name:string; provenance:string; sha256:string; duplicates:number;
  stats:{rows:number; groups:number; missing:Record<string,number>; positives:Record<string,number>}};
export type Rec = {category:string; reason:string; goal:string; success:string; priority:string; topics:string[]};
export type Review = {id:number; decision:string; note:string};
export type Diagnosis = {categories:string[]; model_version:string; recommendations:Rec[];
  evidence:Record<string,{dinilai:number;salah:number;rasio:number|null;materi:string[];butir_salah:number[]}>;
  sensitivity:Record<string,Record<string,number>>};
export type AttemptDetail = {id:number; review:Review|null; diagnosis?:Diagnosis; recommendations?:Rec[];
  answers?:{id:number; prompt:string; value:string; work:string; correct:boolean|null; rubric:string; key:string}[]};
export type Bench = {id:number; predictions:(Solution & {mode:Mode;prompt:string;seconds:number})[];
  report:null|{correct:number;step_score:number;unsupported:number;details:{correct:boolean;notes:string}[]}};
export const features = {konsep:"Konsep", prosedur:"Prosedur", perhitungan:"Perhitungan", pemahaman_soal:"Pemahaman soal"};
export const modes = {ekspresi:"Ekspresi", persamaan:"Persamaan", turunan:"Turunan", integral:"Integral"};
export const pct = (value:number)=>new Intl.NumberFormat("id",{style:"percent",maximumFractionDigits:1}).format(value);
export const time = (value:string)=>new Intl.DateTimeFormat("id",{dateStyle:"medium",timeStyle:"short"}).format(new Date(value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value)?value:value+"Z"));
export const json = (value:unknown):RequestInit=>({method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(value)});
export async function api<T>(path:string, opts?:RequestInit):Promise<T> {
  const response = await fetch("/api"+path,opts);
  const payload = await response.json();
  if (!response.ok) {
    const message = Array.isArray(payload.detail) ? payload.detail.map((e:{loc:string[];msg:string})=>e.loc.slice(1).join(".")+" — "+e.msg).join(" · ") : payload.detail;
    throw new Error(message || "Permintaan gagal.");
  }
  return payload as T;
}
