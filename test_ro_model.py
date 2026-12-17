"""Модульні тести для перевірки відповідності розрахунків моделі даним Google Colab."""

import unittest

from ro_model import (
    find_xr2_for_cv1_eq_ci,
    membrana,
    rozdiluvach,
    solve_ro1,
    solve_ro2,
    zmish2,
    zmishyvach,
)


class TestROModel(unittest.TestCase):
    def test_unit_operations(self) -> None:
        gp, cp, gk, ck = membrana(100.0, 1000.0, 0.99, 0.2)
        self.assertAlmostEqual(gp, 20.0)
        self.assertAlmostEqual(gk, 80.0)
        self.assertAlmostEqual(cp, 10.0)
        self.assertAlmostEqual(ck, 1247.5)

        gr, gs = rozdiluvach(80.0, 0.25)
        self.assertAlmostEqual(gr, 20.0)
        self.assertAlmostEqual(gs, 60.0)

        gi, cv = zmishyvach(20.0, 1247.5, 1000.0, 100.0)
        self.assertAlmostEqual(gi, 80.0)
        self.assertAlmostEqual(cv, 1049.5)

        grr, ckk = zmish2(0.0, 100.0, 0.0, 200.0)
        self.assertEqual((grr, ckk), (0.0, 0.0))

    def test_ro1_matches_colab(self) -> None:
        res = solve_ro1(ci=1000.0, gv=100.0, xz=0.99, xp=0.2, xr=0.77, max_iter=100)
        self.assertAlmostEqual(res.gi, 38.4, places=6)
        self.assertAlmostEqual(res.gk, 80.0, places=6)
        self.assertAlmostEqual(res.gp, 20.0, places=6)
        self.assertAlmostEqual(res.gs, 18.4, places=6)
        self.assertAlmostEqual(res.cv, 1658.460741, places=4)
        self.assertAlmostEqual(res.cp, 16.584607, places=4)
        self.assertAlmostEqual(res.ck, 2068.929775, places=4)
        self.assertTrue(res.balance_ok)

    def test_ro2_matches_colab(self) -> None:
        res = solve_ro2(ci=1000.0, gv=100.0, xz1=0.99, xp1=0.2, xr1=0.2, xr2=0.25, max_iter=100)
        self.assertAlmostEqual(res.gii, 80.0, places=6)
        self.assertAlmostEqual(res.gp1, 20.0, places=6)
        self.assertAlmostEqual(res.gk1, 80.0, places=6)
        self.assertAlmostEqual(res.gp2, 4.0, places=6)
        self.assertAlmostEqual(res.gk2, 16.0, places=6)
        self.assertAlmostEqual(res.cv1, 1000.123765, places=4)
        self.assertAlmostEqual(res.cp1, 10.001238, places=4)
        self.assertAlmostEqual(res.ck1, 1247.654397, places=4)
        self.assertAlmostEqual(res.cp2, 0.100012, places=5)
        self.assertAlmostEqual(res.ck2, 12.476544, places=4)
        self.assertTrue(res.balance_ok)

    def test_find_xr2_for_cv1_eq_ci(self) -> None:
        xr2, _ = find_xr2_for_cv1_eq_ci(ci=1000.0, gv=100.0, xz1=0.99, xp1=0.2, xr1=0.2)
        self.assertIsNotNone(xr2)
        assert xr2 is not None
        res = solve_ro2(ci=1000.0, gv=100.0, xz1=0.99, xp1=0.2, xr1=0.2, xr2=xr2, max_iter=200, stop_on_tol=True)
        self.assertAlmostEqual(res.cv1, 1000.0, places=7)
        self.assertTrue(res.balance_ok)

        xr2_impossible, _ = find_xr2_for_cv1_eq_ci(ci=1000.0, gv=100.0, xz1=0.99, xp1=0.2, xr1=0.9)
        self.assertIsNone(xr2_impossible)


if __name__ == "__main__":
    unittest.main()
