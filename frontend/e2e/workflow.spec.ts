import {expect,test,type Page} from "@playwright/test";
import {readFileSync} from "node:fs";

function credentials(){
  const path=process.env.NALARQ_TEST_CREDENTIALS;
  if(!path) throw new Error("Set NALARQ_TEST_CREDENTIALS ke file kredensial seed untuk database uji baru.");
  return Object.fromEntries(readFileSync(path,"utf8").trim().split("\n").map(row=>row.split("\t")));
}

async function signIn(page:Page,role:string){
  const username="demo."+role;
  await page.goto("/");
  await page.getByLabel("Nama pengguna").fill(username);
  await page.getByLabel("Kata sandi").fill(credentials()[username]);
  await page.getByRole("button",{name:"Masuk",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Ringkasan",exact:true})).toBeVisible();
}

async function signOut(page:Page){
  await page.getByRole("button",{name:"Keluar",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Masuk ke NalarQ"})).toBeVisible();
}

async function open(page:Page, label:string){
  await page.getByRole("navigation",{name:"Navigasi utama"}).getByRole("button",{name:label,exact:true}).click();
}

test("asesmen siswa, verifikasi matematika, telaah guru dan pelepasan rekomendasi",async({page})=>{
  const pageErrors:string[]=[];
  page.on("pageerror",error=>pageErrors.push(error.message));
  await signIn(page,"siswa");
  await open(page,"Ruang matematika");
  await page.getByRole("button",{name:"Selesaikan"}).click();
  await expect(page.getByText("Terverifikasi",{exact:true})).toBeVisible();
  await expect(page.locator(".math-result code")).toHaveText("2, 3");
  await open(page,"Asesmen diagnostik");
  await page.getByRole("button",{name:"Asesmen awal aljabar SMA"}).click();
  await expect(page.getByRole("textbox",{name:"Jawaban",exact:true})).toHaveCount(16);
  for(const input of await page.getByRole("textbox",{name:"Jawaban",exact:true}).all()) await input.fill("0");
  await page.getByRole("button",{name:"Kirim jawaban"}).click();
  await expect(page.getByRole("heading",{name:"Riwayat pengerjaan"})).toBeVisible();
  await signOut(page);
  await signIn(page,"guru");
  await open(page,"Riwayat & telaah");
  await page.getByRole("button",{name:/Asesmen awal aljabar SMA/}).click();
  await expect(page.getByRole("heading",{name:"Indikasi kesulitan"})).toBeVisible();
  await expect(page.getByRole("heading",{name:"Rekomendasi pembelajaran"})).toBeVisible();
  await page.getByLabel("Catatan untuk siswa").fill("Latih contoh dengan langkah bertahap.");
  await page.getByRole("button",{name:"Simpan telaah"}).click();
  await expect(page.getByText("Telaah disimpan.",{exact:true})).toBeVisible();
  await signOut(page);
  await signIn(page,"siswa");
  await open(page,"Riwayat & telaah");
  await page.getByRole("button",{name:/Asesmen awal aljabar SMA/}).click();
  await expect(page.getByRole("heading",{name:"Latihan yang disetujui"})).toBeVisible();
  expect(pageErrors).toEqual([]);
});

test("laboratorium pada layar seluler memuat hasil riil dan menjalankan simulator",async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await signIn(page,"peneliti");
  await expect(page.getByRole("heading",{name:"Perbandingan model awal"})).toBeVisible();
  await expect(page.getByText("Hibrida 50/50",{exact:true})).toBeVisible();
  await page.getByRole("button",{name:"Mode gelap"}).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme","dark");
  await page.getByRole("button",{name:"Buka menu"}).click();
  await open(page,"Simulator kuantum");
  await page.getByRole("button",{name:"Simulasikan"}).click();
  await expect(page.getByRole("columnheader",{name:"Frekuensi shots"})).toBeVisible();
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth);
  expect(overflow).toBe(false);
});

test("administrator melihat sekolah dan log audit melalui API",async({page})=>{
  await signIn(page,"admin");
  await open(page,"Sekolah & akun");
  await expect(page.getByText("SMA NalarQ (fiktif)",{exact:true}).first()).toBeVisible();
  await page.getByLabel("Nama sekolah").fill("Sekolah uji browser");
  await page.getByRole("button",{name:"Tambah sekolah"}).click();
  await expect(page.getByText("Sekolah dibuat.",{exact:true})).toBeVisible();
  await open(page,"Log audit");
  await expect(page.getByText("create_school",{exact:true})).toBeVisible();
});
