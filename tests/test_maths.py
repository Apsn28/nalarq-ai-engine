import pytest

from app.maths import equivalent, grade, solve


@pytest.mark.parametrize("mode,prompt,expected", [
    ("ekspresi","3/4+1/8","7/8"),
    ("ekspresi","(x+3)^2","x^2+6*x+9"),
    ("ekspresi","sin(pi/6)","1/2"),
    ("ekspresi","log(1)+sqrt(16)","4"),
    ("persamaan","-3*x+9=0","3"),
    ("persamaan","x^2-5*x+6=0","2,3"),
    ("persamaan","x^2+1=0","∅"),
    ("persamaan","x^2-2=0","sqrt(2),-sqrt(2)"),
    ("turunan","x^4-3*x+2","4*x^3-3"),
    ("integral","6*x^2+2","2*x^3+2*x+C"),
    ("turunan","(x+1)^2","2*x+2"),
])
def test_solution(mode,prompt,expected):
    solved = solve(mode,prompt)
    assert solved["verified"]
    assert grade(mode,solved["answers"],expected)


@pytest.mark.parametrize("prompt",["x/0","0/0","log(0)","0*sqrt(-2)","1/x","x^100","(x^10)^10",
                                  "tan(pi/2)","2x+1","3^0.5","1e-200","not_x","x[0]"])
def test_rejects_outside_grammar(prompt):
    with pytest.raises(ValueError):
        solve("ekspresi",prompt)


def test_non_equivalent():
    assert not equivalent("x^2","x")
    assert not grade("persamaan",["2","3"],"2,2")
