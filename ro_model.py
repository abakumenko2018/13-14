"""Модуль розрахунку параметрів одноступеневої (ЗОУ-1) та двоступеневої (ЗОУ-2)
установок зворотного осмосу на основі ітераційного методу матеріального балансу.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


def zmishyvach(gr: float, ck: float, ci: float, gv: float) -> tuple[float, float]:
    """Змішувач вихідної води та потоку рециклу.

    Args:
        gr: Витрата потоку рециклу.
        ck: Концентрація солей у потоці рециклу.
        ci: Концентрація солей у вихідній воді.
        gv: Загальна витрата на вході в мембранний елемент (const).

    Returns:
        Кортеж (Gi, Cv): витрата вихідної води та концентрація перед мембраною.
    """
    if gv <= 0:
        raise ValueError("Загальна витрата Gv має бути додатною.")
    gi = gv - gr
    cv = (gr * ck + gi * ci) / gv
    return gi, cv


def rozdiluvach(gk: float, xr: float) -> tuple[float, float]:
    """Розділювач потоку концентрату на рецикл та скид.

    Args:
        gk: Витрата концентрату після мембрани.
        xr: Частка концентрату, що повертається на рецикл (0..1).

    Returns:
        Кортеж (Gr, Gs): витрата рециклу та витрата скидного концентрату.
    """
    gr = gk * xr
    gs = gk - gr
    return gr, gs


def membrana(gv: float, cv: float, xz: float, xp: float) -> tuple[float, float, float, float]:
    """Розрахунок мембранного елемента (ступеня).

    Args:
        gv: Витрата води на вході в мембрану.
        cv: Концентрація солей на вході в мембрану.
        xz: Селективність (ступінь затримання солей), 0..1.
        xp: Ступінь відбору перміату (вихід перміату), 0..1 (строго < 1).

    Returns:
        Кортеж (Gp, Cp, Gk, Ck): витрата і концентрація перміату та концентрату.
    """
    if not (0.0 <= xp < 1.0):
        raise ValueError("Вихід перміату Xp має бути в межах [0, 1).")
    if not (0.0 <= xz <= 1.0):
        raise ValueError("Селективність Xz має бути в межах [0, 1].")
    gp = gv * xp
    gk = gv - gp
    cp = cv * (1.0 - xz)
    ck = (gv * cv - gp * cp) / gk
    return gp, cp, gk, ck


def zmish2(gr1: float, ck1: float, gr2: float, ck2: float) -> tuple[float, float]:
    """Змішувач двох потоків рециклу (для двоступеневої схеми ЗОУ-2).

    Args:
        gr1: Витрата рециклу 1-го ступеня.
        ck1: Концентрація рециклу 1-го ступеня.
        gr2: Витрата рециклу 2-го ступеня.
        ck2: Концентрація рециклу 2-го ступеня.

    Returns:
        Кортеж (Gr, Ck): сумарна витрата та усереднена концентрація рециклу.
    """
    gr = gr1 + gr2
    if gr == 0:
        return 0.0, 0.0
    ck = (gr1 * ck1 + gr2 * ck2) / gr
    return gr, ck


@dataclass
class RO1Result:
    """Результати розрахунку одноступеневої установки ЗОУ-1."""

    ci: float
    gv: float
    xz: float
    xp: float
    xr: float
    gi: float
    cv: float
    gp: float
    cp: float
    gk: float
    ck: float
    gr: float
    gs: float
    lp: float
    rp: float
    delta: float
    balance_ok: bool
    iterations: int
    converged: bool
    cv_history: list[float] = field(default_factory=list)

    @property
    def system_recovery(self) -> float:
        """Загальний вихід перміату системи (Gp / Gi)."""
        return self.gp / self.gi if self.gi > 0 else 0.0

    @property
    def salt_rejection_system(self) -> float:
        """Загальне знесолення відносно вихідної води: 1 - Cp / Ci."""
        return 1.0 - (self.cp / self.ci) if self.ci > 0 else 0.0

    @property
    def concentration_factor(self) -> float:
        """Кратність концентрування (Ck / Ci)."""
        return self.ck / self.ci if self.ci > 0 else 0.0


@dataclass
class RO2Result:
    """Результати розрахунку двоступеневої установки ЗОУ-2."""

    ci: float
    gv: float
    xz1: float
    xp1: float
    xz2: float
    xp2: float
    xr1: float
    xr2: float
    gii: float
    cv1: float
    gp1: float
    cp1: float
    gk1: float
    ck1: float
    gp2: float
    cp2: float
    gk2: float
    ck2: float
    gr1: float
    gs1: float
    gr2: float
    gs2: float
    grr: float
    ckk: float
    lp: float
    rp: float
    delta: float
    balance_ok: bool
    iterations: int
    converged: bool
    cv1_history: list[float] = field(default_factory=list)

    @property
    def system_recovery(self) -> float:
        """Загальний вихід перміату системи (Gp2 / Gii)."""
        return self.gp2 / self.gii if self.gii > 0 else 0.0

    @property
    def salt_rejection_system(self) -> float:
        """Загальне знесолення відносно вихідної води: 1 - Cp2 / Ci."""
        return 1.0 - (self.cp2 / self.ci) if self.ci > 0 else 0.0

    @property
    def cv1_ci_diff(self) -> float:
        """Відхилення концентрації перед 1-м ступенем від вихідної (Cv1 - Ci)."""
        return self.cv1 - self.ci


def solve_ro1(
    ci: float,
    gv: float,
    xz: float,
    xp: float,
    xr: float,
    cv_init: Optional[float] = None,
    max_iter: int = 100,
    tol: float = 1e-9,
    stop_on_tol: bool = False,
    balance_tol: float = 1e-4,
) -> RO1Result:
    """Виконує ітераційний розрахунок одноступеневої установки ЗОУ-1.

    За замовчуванням (`stop_on_tol=False, max_iter=100`) повторює цикл 100 ітерацій,
    як у вихідному блокноті Colab, або зупиняється за збіжністю, якщо `stop_on_tol=True`.
    """
    if ci < 0 or gv <= 0:
        raise ValueError("Концентрація Ci має бути >= 0, а витрата Gv > 0.")
    if not (0.0 <= xr <= 1.0):
        raise ValueError("Частка рециклу Xr має бути в межах [0, 1].")
    if xr == 1.0 and xp == 0.0:
        raise ValueError("За Xr = 1 і Xp = 0 відсутній вихід із системи.")

    cv = 1.2 * ci if cv_init is None else cv_init
    history: list[float] = [cv]
    converged = False
    iterations = 0

    gp = cp = gk = ck = gr = gs = gi = 0.0
    for i in range(1, max_iter + 1):
        gp, cp, gk, ck = membrana(gv, cv, xz, xp)
        gr, gs = rozdiluvach(gk, xr)
        gi, cv_next = zmishyvach(gr, ck, ci, gv)
        iterations = i
        history.append(cv_next)
        if abs(cv_next - cv) <= tol:
            converged = True
            cv = cv_next
            if stop_on_tol:
                break
        cv = cv_next

    # Останнє узгодження вихідних потоків мембрани та розділювача з фінальним Cv
    gp, cp, gk, ck = membrana(gv, cv, xz, xp)
    gr, gs = rozdiluvach(gk, xr)
    gi, _ = zmishyvach(gr, ck, ci, gv)

    lp = gi * ci
    rp = gp * cp + gs * ck
    delta = lp - rp
    balance_ok = abs(delta) <= balance_tol

    return RO1Result(
        ci=ci,
        gv=gv,
        xz=xz,
        xp=xp,
        xr=xr,
        gi=gi,
        cv=cv,
        gp=gp,
        cp=cp,
        gk=gk,
        ck=ck,
        gr=gr,
        gs=gs,
        lp=lp,
        rp=rp,
        delta=delta,
        balance_ok=balance_ok,
        iterations=iterations,
        converged=converged,
        cv_history=history,
    )


def solve_ro2(
    ci: float,
    gv: float,
    xz1: float,
    xp1: float,
    xr1: float,
    xr2: float,
    xz2: Optional[float] = None,
    xp2: Optional[float] = None,
    cv1_init: Optional[float] = None,
    max_iter: int = 100,
    tol: float = 1e-9,
    stop_on_tol: bool = False,
    balance_tol: float = 1e-4,
) -> RO2Result:
    """Виконує ітераційний розрахунок двоступеневої установки ЗОУ-2 (2-й ступінь по перміату)."""
    if ci < 0 or gv <= 0:
        raise ValueError("Концентрація Ci має бути >= 0, а витрата Gv > 0.")
    if not (0.0 <= xr1 <= 1.0) or not (0.0 <= xr2 <= 1.0):
        raise ValueError("Частки рециклу Xr1 та Xr2 мають бути в межах [0, 1].")

    eff_xz2 = xz1 if xz2 is None else xz2
    eff_xp2 = xp1 if xp2 is None else xp2

    cv1 = 1.1 * ci if cv1_init is None else cv1_init
    history: list[float] = [cv1]
    converged = False
    iterations = 0

    gp1 = cp1 = gk1 = ck1 = 0.0
    gp2 = cp2 = gk2 = ck2 = 0.0
    gr1 = gs1 = gr2 = gs2 = grr = ckk = gii = 0.0

    for i in range(1, max_iter + 1):
        gp1, cp1, gk1, ck1 = membrana(gv, cv1, xz1, xp1)
        gp2, cp2, gk2, ck2 = membrana(gp1, cp1, eff_xz2, eff_xp2)
        gr1, gs1 = rozdiluvach(gk1, xr1)
        gr2, gs2 = rozdiluvach(gk2, xr2)
        grr, ckk = zmish2(gr1, ck1, gr2, ck2)
        gii, cv1_next = zmishyvach(grr, ckk, ci, gv)
        iterations = i
        history.append(cv1_next)
        if abs(cv1_next - cv1) <= tol:
            converged = True
            cv1 = cv1_next
            if stop_on_tol:
                break
        cv1 = cv1_next

    gp1, cp1, gk1, ck1 = membrana(gv, cv1, xz1, xp1)
    gp2, cp2, gk2, ck2 = membrana(gp1, cp1, eff_xz2, eff_xp2)
    gr1, gs1 = rozdiluvach(gk1, xr1)
    gr2, gs2 = rozdiluvach(gk2, xr2)
    grr, ckk = zmish2(gr1, ck1, gr2, ck2)
    gii, _ = zmishyvach(grr, ckk, ci, gv)

    lp = gii * ci
    rp = gp2 * cp2 + gs1 * ck1 + gs2 * ck2
    delta = lp - rp
    balance_ok = abs(delta) <= balance_tol

    return RO2Result(
        ci=ci,
        gv=gv,
        xz1=xz1,
        xp1=xp1,
        xz2=eff_xz2,
        xp2=eff_xp2,
        xr1=xr1,
        xr2=xr2,
        gii=gii,
        cv1=cv1,
        gp1=gp1,
        cp1=cp1,
        gk1=gk1,
        ck1=ck1,
        gp2=gp2,
        cp2=cp2,
        gk2=gk2,
        ck2=ck2,
        gr1=gr1,
        gs1=gs1,
        gr2=gr2,
        gs2=gs2,
        grr=grr,
        ckk=ckk,
        lp=lp,
        rp=rp,
        delta=delta,
        balance_ok=balance_ok,
        iterations=iterations,
        converged=converged,
        cv1_history=history,
    )


def find_xr2_for_cv1_eq_ci(
    ci: float,
    gv: float,
    xz1: float,
    xp1: float,
    xr1: float,
    xz2: Optional[float] = None,
    xp2: Optional[float] = None,
) -> tuple[Optional[float], str]:
    """Знаходить точне значення Xr2, за якого виконується умова Cv1 == Ci.

    Повертає (xr2, повідомлення). Якщо розв'язок виходить за межі [0, 1], повертає (None, пояснення).
    """
    if ci <= 0:
        return None, "Для підбору Xr2 концентрація Ci має бути більшою за 0."

    eff_xz2 = xz1 if xz2 is None else xz2
    eff_xp2 = xp1 if xp2 is None else xp2

    gp1, cp1, gk1, ck1 = membrana(gv, ci, xz1, xp1)
    _, _, gk2, ck2 = membrana(gp1, cp1, eff_xz2, eff_xp2)

    if gk2 <= 0:
        return None, "Витрата концентрату 2-го ступеня Gk2 дорівнює 0."

    gr1 = gk1 * xr1
    numerator = gr1 * (ck1 - ci)
    denominator = gk2 * (ci - ck2)

    if abs(denominator) < 1e-12:
        if abs(numerator) < 1e-12:
            return 0.0, "Умова Cv1 = Ci виконується для будь-якого Xr2."
        return None, "Неможливо підібрати Xr2: Ck2 дорівнює Ci."

    xr2 = numerator / denominator
    if xr2 < 0.0 or xr2 > 1.0:
        return (
            None,
            f"Для Xr1 = {xr1:.3f} теоретичне значення Xr2 = {xr2:.4f} виходить за межі [0, 1]. "
            "Зменште Xr1, щоб умова Cv1 = Ci була досяжною.",
        )

    return xr2, f"Знайдено точне значення Xr2 = {xr2:.6f}, за якого Cv1 = Ci."
