"""Unit and performance tests for the pre-compiled AST Excel formula evaluator."""

from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from typing import Any
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from excel_eval import (  # noqa: E402
    FormulaEvalError,
    _eval_ast,
    compile_workbook,
    evaluate_and_inject_cached_values,
    evaluate_workbook_dict,
    load_workbook_cells,
    tokenize,
)


class ExcelEvalTests(unittest.TestCase):
    def test_internal_edit_link(self) -> None:
        """A task link must stay inside the workbook and return its visible label."""
        formula = '=HYPERLINK("#\'Inputs\'!"&A1,"Edit "&A1)'
        graph = compile_workbook({("Inputs", "B1"): formula}, {"Inputs"})
        self.assertEqual(graph.evaluate({("Inputs", "A1"): "F51"})["Inputs", "B1"], "Edit F51")
        with self.assertRaises(FormulaEvalError):
            compile_workbook({("Inputs", "B1"): '=HYPERLINK("https://example.com","Edit")'}, {"Inputs"}).evaluate({})

        with self.assertRaises(FormulaEvalError):
            compile_workbook({("Inputs", "B1"): '=HYPERLINK("#Inputs!E8","Edit F51")'}, {"Inputs"}).evaluate({})

    def test_reuse_only_identical_formula_graphs(self) -> None:
        """Literal edits must recalculate. Formula or sheet edits require validation again."""
        cells = {("Loan", "D8"): "='Rates'!C1*2"}
        sheets = {"Loan", "Rates"}
        graph = compile_workbook(cells, sheets)
        another = compile_workbook(dict(cells), set(sheets))
        self.assertIs(graph, another)
        for rate in (0.03, 0.05):
            self.assertAlmostEqual(another.evaluate({("Rates", "C1"): rate})["Loan", "D8"], rate * 2)
        with self.assertRaisesRegex(FormulaEvalError, "Unknown sheet"):
            compile_workbook(cells, {"Loan"})
        cells["Loan", "D8"] = "=D8"
        with self.assertRaisesRegex(FormulaEvalError, "Circular"):
            compile_workbook(cells, sheets)
        self.assertAlmostEqual(graph.evaluate({("Rates", "C1"): 0.1})["Loan", "D8"], 0.2)

    def test_compilation_tokenizes_each_formula_once(self) -> None:
        formulas = {
            ("Model", "B1"): "=SUM('Other sheet'!$A$2:$A$1)",
            ("Other sheet", "A1"): "=2",
            ("Other sheet", "A2"): "=3",
        }
        with patch("excel_eval.tokenize", wraps=tokenize) as tokenization:
            values, order = evaluate_workbook_dict({}, formulas, {"Model", "Other sheet"})
        self.assertEqual(tokenization.call_count, len(formulas))
        self.assertEqual(order[-1], ("Model", "B1"))
        self.assertEqual(values[("Model", "B1")], 5)

    def test_streaming_reader_uses_real_cells_when_sheet_dimensions_are_stale(self) -> None:
        for source_value in (40, "=1/0"):
            with self.subTest(source_value=source_value), TemporaryDirectory() as directory:
                source = Path(directory) / "source.xlsx"
                understated = Path(directory) / "understated.xlsx"
                book = Workbook()
                book.active["A1"] = "=D100+2"
                book.active["D100"] = source_value
                book.save(source)
                book.close()
                with ZipFile(source) as original, ZipFile(understated, "w") as modified:
                    for name in original.namelist():
                        contents = original.read(name)
                        if name == "xl/worksheets/sheet1.xml":
                            self.assertIn(b'<dimension ref="A1:D100"', contents)
                            contents = contents.replace(b'<dimension ref="A1:D100"', b'<dimension ref="A1:A1"')
                        modified.writestr(name, contents)

                if source_value == 40:
                    values = evaluate_and_inject_cached_values(understated)
                    self.assertEqual(values[("Sheet", "A1")], 42)
                else:
                    before = understated.read_bytes()
                    with self.assertRaisesRegex(FormulaEvalError, r"Sheet!D100.+#DIV/0!"):
                        evaluate_and_inject_cached_values(understated)
                    self.assertEqual(understated.read_bytes(), before)

    def test_string_concat_text_formatting_and_escaped_sheets(self) -> None:
        sheets = {"Inputs", "Chip & Cooling Specs", "O'Brien"}
        literals = {
            ("Inputs", "C4"): 1,
            ("Inputs", "E6"): "GB300 Self-Build",
            ("Chip & Cooling Specs", "C6"): 138.0,
            ("O'Brien", "A1"): 0.558,
        }
        formulas = {
            ("Inputs", "D4"): '="Deal "&C4&": "&E6&" ("&TEXT(\'Chip & Cooling Specs\'!C6,"0")&" kW)"',
            ("Inputs", "D5"): '=TEXT(\'O\'\'Brien\'!A1,"0.0%")&" / "&TEXT(2.764,"0.00x")&" / "&TEXT(1234.5,"$#,##0.0")',
            ("Inputs", "D8"): "=IF(ISBLANK(Z99),COUNTA(C4:E6)+SUMPRODUCT(C4:C4,'Chip & Cooling Specs'!C6:C6),0)",
            ("Inputs", "D7"): '=IF("pass"="PASS",TRIM("  ok   now "), "bad")',
        }
        vals, _ = evaluate_workbook_dict(literals, formulas, sheets)
        self.assertEqual(vals[("Inputs", "D4")], "Deal 1: GB300 Self-Build (138 kW)")
        self.assertEqual(vals[("Inputs", "D5")], "55.8% / 2.76x / $1,234.5")
        self.assertEqual(vals[("Inputs", "D8")], 142.0)
        self.assertEqual(vals[("Inputs", "D7")], "ok now")

    def test_lazy_if_iferror_cycle_and_scalar_abs_guards(self) -> None:
        sheets = {"S"}
        vals, _ = evaluate_workbook_dict(
            {("S", "A1"): 0.0, ("S", "A2"): 10.0},
            {
                ("S", "B1"): "=IF(A1>0, A2/A1, 42)",
                ("S", "B2"): "=IFERROR(A2/A1, -1)",
            },
            sheets,
        )
        self.assertEqual(vals[("S", "B1")], 42)
        self.assertEqual(vals[("S", "B2")], -1)

        with self.assertRaises(FormulaEvalError):
            compile_workbook({("S", "A1"): "=B1+1", ("S", "B1"): "=A1+1"}, sheets)

        with self.assertRaises(FormulaEvalError):
            evaluate_workbook_dict({("S", "A1"): -5.0, ("S", "A2"): 2.0}, {("S", "B1"): "=MAX(ABS(A1:A2))"}, sheets)

    def test_blank_ref_semantics_and_quoted_none_literals(self) -> None:
        sheets = {"S"}
        vals, _ = evaluate_workbook_dict(
            {("S", "A1"): 0, ("S", "A2"): 10.0},
            {
                ("S", "B1"): '=Z99=""',
                ("S", "B2"): "=COUNTA(Z99)",
                ("S", "B3"): "=COUNT(Z99)",
                ("S", "B4"): "=ISNUMBER(Z99)",
                ("S", "B5"): "=AVERAGE(Z99, A2)",
                ("S", "B6"): '=IF(A1=0,"None","Active")',
                ("S", "B7"): "=Z99",
            },
            sheets,
        )
        self.assertTrue(vals[("S", "B1")])
        self.assertEqual(vals[("S", "B2")], 0.0)
        self.assertEqual(vals[("S", "B3")], 0.0)
        self.assertFalse(vals[("S", "B4")])
        self.assertEqual(vals[("S", "B5")], 10.0)
        self.assertEqual(vals[("S", "B6")], "None")
        self.assertEqual(vals[("S", "B7")], 0.0)

        with self.assertRaises(FormulaEvalError):
            compile_workbook({("S", "C1"): "=PNone+1"}, sheets)

    def test_index_2d_and_lazy_choose_semantics(self) -> None:
        sheets = {"S"}
        lits = {
            ("S", "A1"): 10.0,
            ("S", "B1"): 20.0,
            ("S", "A2"): 30.0,
            ("S", "B2"): 40.0,
        }
        fms = {
            ("S", "C1"): "=INDEX(A1:B2, 2, 2)",
            ("S", "C2"): "=IFERROR(INDEX(A1:B2, 9, 1), -1)",
            ("S", "C3"): "=CHOOSE(2, 1/0, 99, 1/0)",
        }
        comp = compile_workbook(fms, sheets)
        res = comp.evaluate(lits)
        self.assertEqual(res[("S", "C1")], 40.0)
        self.assertEqual(res[("S", "C2")], -1.0)
        self.assertEqual(res[("S", "C3")], 99.0)

    def test_precompiled_ast_reuses_the_formula_graph_across_12_scenarios(self) -> None:
        xlsx = ROOT / "workbook" / "datacenter-neocloud-model.xlsx"
        literals, formulas, valid_sheets = load_workbook_cells(xlsx)
        compiled = compile_workbook(formulas, valid_sheets)
        if "Inputs" in valid_sheets:
            deal_key, stress_key, check_key = ("Inputs", "C4"), ("Inputs", "C5"), ("Checks", "D18")
        else:
            deal_key, stress_key, check_key = (
                ("02_Assumptions", "C6"),
                ("02_Assumptions", "C10"),
                ("00_Cover_Checks", "D16"),
            )
        expected_nodes = tuple(node for _, _, node in compiled.compiled_nodes)
        self.assertEqual(set(compiled.topo_order), set(formulas))
        self.assertEqual(len(expected_nodes), len(formulas))
        evaluated_nodes: list[tuple[Any, ...]] = []
        depth = 0

        def track_formula(node: tuple[Any, ...], values: dict[tuple[str, str], Any]) -> Any:
            nonlocal depth
            if depth == 0:
                evaluated_nodes.append(node)
            depth += 1
            try:
                return _eval_ast(node, values)
            finally:
                depth -= 1

        def unexpected_compilation(*_args: Any, **_kwargs: Any) -> None:
            raise AssertionError("A scenario evaluation must reuse the compiled formula graph")

        with (
            patch("excel_eval.tokenize", unexpected_compilation),
            patch("excel_eval.ASTCompiler.compile", unexpected_compilation),
            patch("excel_eval.compile_workbook", unexpected_compilation),
            patch("excel_eval._eval_ast", track_formula),
        ):
            for deal in (1, 2, 3, 4):
                for stress in (1, 2, 3):
                    with self.subTest(deal=deal, stress=stress):
                        evaluated_nodes.clear()
                        result = compiled.evaluate(literals | {deal_key: deal, stress_key: stress})
                        self.assertIn(check_key, result)
                        self.assertEqual(len(evaluated_nodes), len(expected_nodes))
                        self.assertTrue(
                            all(actual is expected for actual, expected in zip(evaluated_nodes, expected_nodes))
                        )


if __name__ == "__main__":
    unittest.main()
