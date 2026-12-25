from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
Expr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Mode = Literal["ekspresi","persamaan","turunan","integral"]
Feature = Literal["konsep","prosedur","perhitungan","pemahaman_soal"]


class Credentials(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=80)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Account(Credentials):
    role: Literal["admin","peneliti","guru","siswa"]
    school_id: int | None = None


class Name(BaseModel):
    name: Short


class ClassInput(Name):
    academic_period: Short


class QuestionInput(BaseModel):
    prompt: Text
    topic: Short
    feature: Feature
    difficulty: Literal["Dasar","Menengah","Lanjut"]
    kind: Literal["ekspresi","opsi","uraian"]
    options: list[Short] = Field(default_factory=list, max_length=6)
    rubric: Text
    key: Short

    @model_validator(mode="after")
    def validate_options(self):
        if self.kind == "opsi" and (len(set(self.options))<2 or len(set(self.options))!=len(self.options)
                                   or self.key not in self.options):
            raise ValueError("Pilihan harus unik dan kunci harus ada dalam daftar.")
        if self.kind != "opsi" and self.options:
            raise ValueError("Daftar pilihan hanya untuk pilihan ganda.")
        return self


class AssessmentInput(BaseModel):
    title: Short
    class_id: int
    question_ids: list[int] = Field(min_length=1,max_length=60)


class AnswerInput(BaseModel):
    value: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    work: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""


class Submission(BaseModel):
    answers: dict[int,AnswerInput] = Field(max_length=60)


class ManualGrade(BaseModel):
    correct: bool


class ReviewInput(BaseModel):
    decision: Literal["disetujui","direvisi","ditolak"]
    note: Text


class BarrierInput(BaseModel):
    student_id: int | None = None
    values: dict[Literal["akses","waktu","konsentrasi","prasyarat"], Annotated[int,Field(ge=1,le=5)]]

    @model_validator(mode="after")
    def all_items(self):
        if len(self.values)!=4:
            raise ValueError("Isi semua butir.")
        return self


class MathPrompt(BaseModel):
    mode: Mode
    prompt: Expr


class BenchmarkInput(BaseModel):
    items: list[MathPrompt] = Field(min_length=30,max_length=30)


class BenchmarkKey(BaseModel):
    expected: Expr
    rubric: Text
    step_score: Annotated[int,Field(ge=0,le=2)]
    notes: Short


class BenchmarkKeys(BaseModel):
    items: list[BenchmarkKey] = Field(min_length=30,max_length=30)


class CircuitInput(BaseModel):
    qubits: Literal[2,4,6,8] = 4
    depth: Annotated[int,Field(ge=1,le=3)] = 1
    seed: Annotated[int,Field(ge=0,le=2147483646)] = 42


class Simulation(CircuitInput):
    values: list[Annotated[float,Field(ge=-3.142,le=3.142)]] = Field(min_length=4,max_length=4)
    shots: Annotated[int,Field(ge=1,le=10000)] = 1024
    noise: Annotated[float,Field(ge=0,le=1)] = 0


class Training(CircuitInput):
    dataset_id: int | None = None
