#!/usr/bin/env python3
"""Gera suítes de teste sintéticas (código próprio) para medir a cobertura de formatos do compactador."""
import os
import pathlib
import textwrap

S = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench') + '/synth')
N = 200


def w(p, s):
    p = S / p
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(s).lstrip())


# Go: 40 testes de topo + 1 com 6 subtestes
go_tests = '\n'.join(f'func TestSoma{i:02d}(t *testing.T) {{ if Soma({i}, 1) != {i + 1} {{ t.Fatal("x") }} }}' for i in range(N))
w('go/go.mod', 'module example.com/sintetico\n\ngo 1.22\n')
w('go/calc.go', 'package sintetico\n\nfunc Soma(a, b int) int { return a + b }\n')
w('go/calc_test.go', 'package sintetico\n\nimport "testing"\n\n' + go_tests + '''

func TestTabela(t *testing.T) {
	for _, c := range []struct{ n string; a, b, r int }{{"um", 1, 1, 2}, {"dois", 2, 2, 4}, {"tres", 3, 3, 6}, {"quatro", 4, 4, 8}, {"cinco", 5, 5, 10}, {"seis", 6, 6, 12}} {
		t.Run(c.n, func(t *testing.T) { if Soma(c.a, c.b) != c.r { t.Fatal("x") } })
	}
}
''')

# Rust: 40 testes unitários + 3 doctests
rs_tests = '\n'.join(f'    #[test]\n    fn soma_{i:02d}() {{ assert_eq!(super::soma({i}, 1), {i + 1}); }}' for i in range(N))
w('rust/Cargo.toml', '[package]\nname = "sintetico"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\n')
w('rust/src/lib.rs', '''
/// Soma dois números.
/// ```
/// assert_eq!(sintetico::soma(1, 1), 2);
/// ```
pub fn soma(a: i64, b: i64) -> i64 { a + b }

/// Dobra.
/// ```
/// assert_eq!(sintetico::dobro(2), 4);
/// ```
pub fn dobro(a: i64) -> i64 { a * 2 }

/// Triplica.
/// ```
/// assert_eq!(sintetico::triplo(2), 6);
/// ```
pub fn triplo(a: i64) -> i64 { a * 3 }

#[cfg(test)]
mod tests {
''' + rs_tests + '\n}\n')

# Node: 40 testes node:test (20 ASCII, 10 com acento, 10 com pontuação)
nomes = [f'soma {i} com 1' for i in range(100)] + [f'ação número {i}' for i in range(50)] + [f"retorna 'x' quando vazio {i}" for i in range(50)]
node = "const test = require('node:test');\nconst assert = require('node:assert');\n" + '\n'.join(
    f"test({n!r}, () => {{ assert.strictEqual(1 + {i}, {1 + i}); }});" for i, n in enumerate(nomes))
w('node/package.json', '{"name":"sintetico","version":"1.0.0","scripts":{"test":"node --test"}}\n')
w('node/test/soma.test.js', node + '\n')

# Python pytest: 60 parametrizados + 20 simples + 10 em classe
w('py/test_param.py', '''
import pytest

@pytest.mark.parametrize("a", list(range(60)))
def test_param(a):
    assert a + 1 > a
''' + '\n'.join(f'def test_simples_{i:02d}():\n    assert {i} == {i}\n' for i in range(20)) + '''
class TestClasse:
''' + '\n'.join(f'    def test_metodo_{i:02d}(self):\n        assert True\n' for i in range(10)))

# Python unittest: 30 normais, 10 com docstring, 1 com 10 subTests
w('pyu/test_u.py', '''
import unittest

class TestNormal(unittest.TestCase):
''' + '\n'.join(f'    def test_n{i:02d}(self):\n        self.assertTrue(True)\n' for i in range(30)) + '''
class TestDoc(unittest.TestCase):
''' + '\n'.join(f'    def test_d{i:02d}(self):\n        """Verifica o caso {i} com docstring."""\n        self.assertTrue(True)\n' for i in range(10)) + '''
class TestSub(unittest.TestCase):
    def test_sub(self):
        for i in range(10):
            with self.subTest(i=i):
                self.assertTrue(True)
''')
print('ok', S)
