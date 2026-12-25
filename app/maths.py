"""A bounded mathematical grammar mapped directly to SymPy objects."""
import ast
import operator
import re

import sympy as sp

X = sp.Symbol("x", real=True)
FUNCTIONS = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "log": sp.log,
             "sqrt": sp.sqrt, "exp": sp.exp, "abs": sp.Abs}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow}


def expression(text):
    text = text.strip().replace("^", "**").replace("×", "*").replace("÷", "/").replace("−", "-")
    if not text or len(text) > 160:
        raise ValueError("Ekspresi harus berisi 1–160 karakter.")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Gunakan sintaks eksplisit, misalnya 2*x + 1.") from exc
    if sum(1 for _ in ast.walk(tree)) > 42:
        raise ValueError("Ekspresi terlalu kompleks.")

    def visit(node, depth=0):
        if depth > 8:
            raise ValueError("Ekspresi terlalu dalam.")
        child = lambda n: visit(n, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float) and abs(node.value) <= 1e6:
            value = sp.Rational(str(node.value))
            if int(value.q).bit_length() > 128:
                raise ValueError("Presisi desimal melebihi batas.")
            return value
        if isinstance(node, ast.Name) and node.id in ("x", "pi", "E"):
            return {"x": X, "pi": sp.pi, "E": sp.E}[node.id]
        if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
            value = child(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = child(node.left), child(node.right)
            if isinstance(node.op, ast.Pow) and (not isinstance(right, sp.Integer) or abs(right) > 10):
                raise ValueError("Pangkat harus bilangan bulat dari −10 sampai 10.")
            if isinstance(node.op, ast.Pow):
                if left.count_ops() > 3 or (left.is_polynomial(X) and left.has(X)
                                            and sp.degree(left, X) * abs(right) > 12):
                    raise ValueError("Basis pangkat terlalu kompleks atau derajat melebihi 12.")
            if isinstance(node.op, ast.Div) or isinstance(node.op, ast.Pow) and right < 0:
                denominator = right if isinstance(node.op, ast.Div) else left
                if denominator.is_zero is not False:
                    raise ValueError("Penyebut harus diketahui tidak nol.")
            value = OPS[type(node.op)](left, right)
            if value.is_Rational and max(abs(int(value.p)).bit_length(), int(value.q).bit_length()) > 512:
                raise ValueError("Bilangan terlalu besar.")
            if value.count_ops() > 60:
                raise ValueError("Ekspresi terlalu kompleks.")
            return value
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords):
            arg = child(node.args[0])
            if arg.has(*[f for f in FUNCTIONS.values() if isinstance(f, type)]) or arg.count_ops() > 5:
                raise ValueError("Argumen fungsi terlalu kompleks.")
            if node.func.id in ("log","sqrt","tan") and not arg.is_number:
                raise ValueError("Gunakan argumen numerik untuk log, sqrt, dan tan.")
            if node.func.id == "log" and arg.is_positive is not True:
                raise ValueError("Argumen log harus positif.")
            if node.func.id == "sqrt" and arg.is_nonnegative is not True:
                raise ValueError("Argumen akar harus tidak negatif.")
            if node.func.id == "tan" and sp.cos(arg).is_zero is not False:
                raise ValueError("Tangen tidak terdefinisi atau domain tidak dapat dipastikan.")
            if node.func.id == "exp" and arg.is_number and abs(arg) > 100:
                raise ValueError("Argumen exp di luar batas.")
            return FUNCTIONS[node.func.id](arg)
        raise ValueError("Ekspresi di luar cakupan tata bahasa.")

    result = visit(tree.body)
    if result.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or result.is_real is False:
        raise ValueError("Gunakan ekspresi dengan hasil terdefinisi di bilangan real.")
    return result


def equivalent(first, second):
    try:
        return sp.simplify(expression(first) - expression(second)).is_zero is True
    except ValueError:
        return False


def solve(mode, prompt):
    if mode == "persamaan":
        if prompt.count("=") != 1:
            raise ValueError("Gunakan satu tanda sama dengan, misalnya x^2-5*x+6=0.")
        left, right = map(expression, prompt.split("="))
        equation = left - right
        if not equation.is_polynomial(X):
            raise ValueError("Mode persamaan mendukung polinom linear dan kuadrat.")
        polynomial = sp.Poly(equation, X)
        degree = polynomial.degree()
        if degree not in (1, 2):
            raise ValueError("Persamaan harus berderajat 1 atau 2 dengan solusi real berhingga.")
        roots = sp.solveset(equation, X, domain=sp.S.Reals)
        steps = [f"Pindahkan semua suku ke kiri: {equation} = 0."]
        if degree == 1:
            a, b = polynomial.all_coeffs()
            steps.append(f"Untuk a·x+b=0, gunakan x=−b/a dengan a={a} dan b={b}.")
        else:
            a, b, c = polynomial.all_coeffs()
            steps.append(f"Diskriminan b²−4ac = {sp.simplify(b*b-4*a*c)}. Gunakan x=(−b±√D)/(2a) jika D ≥ 0.")
        if roots == sp.S.EmptySet:
            return dict(answer="∅", answers=[], steps=steps + ["Diskriminan negatif sehingga himpunan solusi real kosong."], verified=True)
        if not isinstance(roots, sp.FiniteSet):
            raise ValueError("Himpunan akar tidak dapat ditentukan dalam cakupan ini.")
        values = list(roots)
        checked = all(sp.simplify(left.subs(X,r)-right.subs(X,r)) == 0 for r in values)
        steps.append("Verifikasi setiap akar dengan substitusi ke persamaan awal.")
        return dict(answer=", ".join(map(str, values)), answers=list(map(str,values)), steps=steps, verified=checked)

    value = expression(prompt)
    if mode in ("turunan", "integral"):
        if not value.is_polynomial(X):
            raise ValueError("Mode kalkulus mendukung polinom dalam x.")
        polynomial = sp.Poly(value, X)
        terms = polynomial.terms()
        if mode == "turunan":
            rule = "Terapkan d(a·x^n)/dx = a·n·x^(n−1) pada setiap suku."
            result = sum((a*n*X**(n-1) for (n,), a in terms if n), sp.S.Zero)
            verified = sp.diff(value, X) == result.expand()
        else:
            rule = "Terapkan integral a·x^n = a·x^(n+1)/(n+1) + C."
            result = sum((a*X**(n+1)/(n+1) for (n,), a in terms), sp.S.Zero)
            verified = sp.expand(sp.diff(result, X)-value) == 0
        answer = str(result)
        return dict(answer=answer + (" + C" if mode == "integral" else ""), answers=[answer],
                    steps=[f"Susun polinom sebagai {polynomial.as_expr()}.", rule, f"Gabungkan hasil: {result}."],
                    verified=bool(verified))
    if mode != "ekspresi":
        raise ValueError("Mode tidak dikenal.")
    result = sp.expand(value) if value.is_polynomial(X) else value
    return dict(answer=str(result), answers=[str(result)],
                steps=["Hitung dari subekspresi terdalam sesuai urutan operasi.", f"Bentuk eksak: {result}."],
                verified=bool(sp.simplify(value-result) == 0))


def grade(mode, solutions, expected):
    if mode == "persamaan":
        keys = expected.split(",") if expected.strip() != "∅" else []
        return (len(solutions) == len(keys)
                and all(any(equivalent(s, k) for s in solutions) for k in keys)
                and all(any(equivalent(s, k) for k in keys) for s in solutions))
    if mode == "integral":
        try:
            return bool(sp.simplify(sp.diff(expression(solutions[0])-expression(strip_constant(expected)), X)) == 0)
        except (ValueError, IndexError):
            return False
    return len(solutions) == 1 and equivalent(solutions[0], expected)


def strip_constant(value):
    return re.sub(r"\s*\+\s*[Cc]\s*$", "", value)
