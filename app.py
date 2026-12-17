"""Веб-додаток Streamlit для розрахунку параметрів одноступеневої (ЗОУ-1)
та двоступеневої (ЗОУ-2) установок зворотного осмосу.
"""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from ro_model import (
    RO1Result,
    RO2Result,
    find_xr2_for_cv1_eq_ci,
    solve_ro1,
    solve_ro2,
)

st.set_page_config(
    page_title="Розрахунок ЗОУ-1 / ЗОУ-2",
    page_icon="💧",
    layout="wide",
)

# Значення за замовчуванням з вихідного Google Colab блокнота
DEFAULTS = {
    "flow_unit": "м³/год",
    "conc_unit": "мг/л",
    "ci": 1000.0,
    "gv": 100.0,
    "xz1": 0.99,
    "xp1": 0.20,
    "ro1_xr": 0.77,
    "ro2_xr1": 0.20,
    "ro2_xr2": 0.25,
    "ro2_same_stage": True,
    "ro2_xz2": 0.99,
    "ro2_xp2": 0.20,
    "max_iter": 100,
    "stop_on_tol": False,
}


def init_state() -> None:
    """Ініціалізує параметри в session_state при першому запуску."""
    for key, val in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = val


def reset_to_colab_defaults() -> None:
    """Callback для скидання параметрів до вихідних значень з Colab."""
    for key, val in DEFAULTS.items():
        st.session_state[key] = val
    st.session_state.pop("xr2_solve_msg", None)


def apply_auto_xr2() -> None:
    """Callback для автопідбору Xr2 за умови Cv1 = Ci."""
    xz2 = st.session_state["xz1"] if st.session_state["ro2_same_stage"] else st.session_state["ro2_xz2"]
    xp2 = st.session_state["xp1"] if st.session_state["ro2_same_stage"] else st.session_state["ro2_xp2"]
    xr2_found, msg = find_xr2_for_cv1_eq_ci(
        ci=st.session_state["ci"],
        gv=st.session_state["gv"],
        xz1=st.session_state["xz1"],
        xp1=st.session_state["xp1"],
        xr1=st.session_state["ro2_xr1"],
        xz2=xz2,
        xp2=xp2,
    )
    if xr2_found is not None:
        st.session_state["ro2_xr2"] = round(float(xr2_found), 6)
        st.session_state["xr2_solve_msg"] = ("success", msg)
    else:
        st.session_state["xr2_solve_msg"] = ("warning", msg)


def render_ro1_svg(res: RO1Result, flow_u: str, conc_u: str) -> str:
    """Формує SVG-мнемосхему одноступеневої установки ЗОУ-1."""
    fu = html.escape(flow_u)
    cu = html.escape(conc_u)
    return f"""
<div style="overflow-x:auto; padding: 8px 0;">
<svg viewBox="0 0 880 290" width="100%" style="max-width:880px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:12px; font-family: sans-serif;">
  <defs>
    <marker id="arrow1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
    </marker>
    <marker id="arrow-blue1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7"/>
    </marker>
    <marker id="arrow-amber1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#d97706"/>
    </marker>
  </defs>

  <!-- Подача Gi, Ci -->
  <line x1="20" y1="110" x2="145" y2="110" stroke="#334155" stroke-width="2.5" marker-end="url(#arrow1)"/>
  <text x="24" y="92" font-size="12" font-weight="700" fill="#0f172a">Вихідна вода (Gi, Ci)</text>
  <text x="24" y="132" font-size="12" fill="#334155">{res.gi:.2f} {fu} | {res.ci:.2f} {cu}</text>

  <!-- Змішувач -->
  <rect x="150" y="75" width="120" height="70" rx="10" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
  <text x="210" y="106" font-size="13" font-weight="700" text-anchor="middle" fill="#0c4a6e">Змішувач</text>
  <text x="210" y="125" font-size="11" text-anchor="middle" fill="#0369a1">zmishyvach</text>

  <!-- Gv, Cv -->
  <line x1="270" y1="110" x2="395" y2="110" stroke="#334155" stroke-width="2.5" marker-end="url(#arrow1)"/>
  <text x="332" y="92" font-size="12" font-weight="700" text-anchor="middle" fill="#0f172a">Gv, Cv</text>
  <text x="332" y="132" font-size="12" text-anchor="middle" fill="#334155">{res.gv:.2f} | {res.cv:.2f}</text>

  <!-- Мембрана -->
  <rect x="400" y="65" width="150" height="90" rx="10" fill="#dcfce7" stroke="#16a34a" stroke-width="2"/>
  <text x="475" y="102" font-size="13" font-weight="700" text-anchor="middle" fill="#14532d">Мембрана ЗОУ-1</text>
  <text x="475" y="121" font-size="11" text-anchor="middle" fill="#166534">Xz={res.xz:.3f}, Xp={res.xp:.2f}</text>

  <!-- Перміат Gp, Cp -->
  <line x1="475" y1="65" x2="475" y2="25" stroke="#0284c7" stroke-width="2.5"/>
  <line x1="475" y1="25" x2="775" y2="25" stroke="#0284c7" stroke-width="2.5" marker-end="url(#arrow-blue1)"/>
  <text x="625" y="18" font-size="12" font-weight="700" text-anchor="middle" fill="#0369a1">Перміат (Gp, Cp): {res.gp:.2f} {fu} | {res.cp:.2f} {cu}</text>

  <!-- Концентрат Gk, Ck -->
  <line x1="550" y1="110" x2="645" y2="110" stroke="#d97706" stroke-width="2.5" marker-end="url(#arrow-amber1)"/>
  <text x="598" y="92" font-size="12" font-weight="700" text-anchor="middle" fill="#92400e">Gk, Ck</text>
  <text x="598" y="132" font-size="12" text-anchor="middle" fill="#92400e">{res.gk:.2f} | {res.ck:.2f}</text>

  <!-- Розділювач -->
  <rect x="650" y="75" width="120" height="70" rx="10" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
  <text x="710" y="106" font-size="13" font-weight="700" text-anchor="middle" fill="#78350f">Розділювач</text>
  <text x="710" y="125" font-size="11" text-anchor="middle" fill="#92400e">Xr = {res.xr:.3f}</text>

  <!-- Скид концентрату Gs, Ck -->
  <line x1="770" y1="110" x2="860" y2="110" stroke="#d97706" stroke-width="2.5" marker-end="url(#arrow-amber1)"/>
  <text x="815" y="92" font-size="12" font-weight="700" text-anchor="middle" fill="#92400e">Скид (Gs)</text>
  <text x="815" y="132" font-size="12" text-anchor="middle" fill="#92400e">{res.gs:.2f} {fu}</text>

  <!-- Рецикл Gr, Ck -->
  <path d="M 710 145 L 710 230 L 210 230 L 210 150" fill="none" stroke="#d97706" stroke-width="2.5" stroke-dasharray="6,4" marker-end="url(#arrow-amber1)"/>
  <text x="460" y="220" font-size="12" font-weight="700" text-anchor="middle" fill="#92400e">Рецикл (Gr, Ck): {res.gr:.2f} {fu} | {res.ck:.2f} {cu}</text>
</svg>
</div>
"""


def render_ro2_svg(res: RO2Result, flow_u: str, conc_u: str) -> str:
    """Формує SVG-мнемосхему двоступеневої установки ЗОУ-2."""
    fu = html.escape(flow_u)
    cu = html.escape(conc_u)
    return f"""
<div style="overflow-x:auto; padding: 8px 0;">
<svg viewBox="0 0 980 410" width="100%" style="max-width:980px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:12px; font-family: sans-serif;">
  <defs>
    <marker id="arrow2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
    </marker>
    <marker id="arrow-blue2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7"/>
    </marker>
    <marker id="arrow-amber2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#d97706"/>
    </marker>
  </defs>

  <!-- Подача Gii, Ci -->
  <line x1="20" y1="120" x2="135" y2="120" stroke="#334155" stroke-width="2.5" marker-end="url(#arrow2)"/>
  <text x="22" y="100" font-size="12" font-weight="700" fill="#0f172a">Вихідна (Gii, Ci)</text>
  <text x="22" y="140" font-size="12" fill="#334155">{res.gii:.2f} {fu} | {res.ci:.2f} {cu}</text>

  <!-- Змішувач вхідний -->
  <rect x="140" y="85" width="110" height="70" rx="10" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
  <text x="195" y="116" font-size="12" font-weight="700" text-anchor="middle" fill="#0c4a6e">Змішувач</text>
  <text x="195" y="134" font-size="11" text-anchor="middle" fill="#0369a1">вхідний</text>

  <!-- Gv, Cv1 -->
  <line x1="250" y1="120" x2="345" y2="120" stroke="#334155" stroke-width="2.5" marker-end="url(#arrow2)"/>
  <text x="297" y="100" font-size="12" font-weight="700" text-anchor="middle" fill="#0f172a">Gv, Cv1</text>
  <text x="297" y="140" font-size="11" text-anchor="middle" fill="#334155">{res.gv:.2f} | {res.cv1:.2f}</text>

  <!-- Ступінь 1 -->
  <rect x="350" y="75" width="140" height="90" rx="10" fill="#dcfce7" stroke="#16a34a" stroke-width="2"/>
  <text x="420" y="110" font-size="13" font-weight="700" text-anchor="middle" fill="#14532d">Ступінь 1</text>
  <text x="420" y="130" font-size="11" text-anchor="middle" fill="#166534">Xz1={res.xz1:.3f}, Xp1={res.xp1:.2f}</text>

  <!-- Перміат 1 -> Ступінь 2 -->
  <line x1="490" y1="100" x2="595" y2="100" stroke="#0284c7" stroke-width="2.5" marker-end="url(#arrow-blue2)"/>
  <text x="542" y="84" font-size="11" font-weight="700" text-anchor="middle" fill="#0369a1">Gp1, Cp1</text>
  <text x="542" y="116" font-size="11" text-anchor="middle" fill="#0369a1">{res.gp1:.2f} | {res.cp1:.2f}</text>

  <!-- Ступінь 2 -->
  <rect x="600" y="55" width="140" height="90" rx="10" fill="#dcfce7" stroke="#16a34a" stroke-width="2"/>
  <text x="670" y="90" font-size="13" font-weight="700" text-anchor="middle" fill="#14532d">Ступінь 2</text>
  <text x="670" y="110" font-size="11" text-anchor="middle" fill="#166534">Xz2={res.xz2:.3f}, Xp2={res.xp2:.2f}</text>

  <!-- Фінальний перміат Gp2, Cp2 -->
  <line x1="740" y1="85" x2="950" y2="85" stroke="#0284c7" stroke-width="2.5" marker-end="url(#arrow-blue2)"/>
  <text x="845" y="70" font-size="12" font-weight="700" text-anchor="middle" fill="#0369a1">Перміат (Gp2, Cp2)</text>
  <text x="845" y="103" font-size="12" text-anchor="middle" fill="#0369a1">{res.gp2:.2f} {fu} | {res.cp2:.3f} {cu}</text>

  <!-- Концентрат 1 -> Розділювач 1 -->
  <line x1="420" y1="165" x2="420" y2="215" stroke="#d97706" stroke-width="2.5" marker-end="url(#arrow-amber2)"/>
  <text x="430" y="195" font-size="11" font-weight="700" fill="#92400e">Gk1={res.gk1:.1f}, Ck1={res.ck1:.1f}</text>

  <rect x="360" y="220" width="120" height="60" rx="10" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
  <text x="420" y="246" font-size="12" font-weight="700" text-anchor="middle" fill="#78350f">Розділювач 1</text>
  <text x="420" y="264" font-size="11" text-anchor="middle" fill="#92400e">Xr1 = {res.xr1:.3f}</text>

  <!-- Скид Gs1 -->
  <line x1="480" y1="250" x2="555" y2="250" stroke="#d97706" stroke-width="2.5" marker-end="url(#arrow-amber2)"/>
  <text x="518" y="242" font-size="11" font-weight="700" text-anchor="middle" fill="#92400e">Gs1: {res.gs1:.2f}</text>

  <!-- Концентрат 2 -> Розділювач 2 -->
  <line x1="670" y1="145" x2="670" y2="215" stroke="#d97706" stroke-width="2.5" marker-end="url(#arrow-amber2)"/>
  <text x="680" y="195" font-size="11" font-weight="700" fill="#92400e">Gk2={res.gk2:.1f}, Ck2={res.ck2:.2f}</text>

  <rect x="610" y="220" width="120" height="60" rx="10" fill="#fef3c7" stroke="#d97706" stroke-width="2"/>
  <text x="670" y="246" font-size="12" font-weight="700" text-anchor="middle" fill="#78350f">Розділювач 2</text>
  <text x="670" y="264" font-size="11" text-anchor="middle" fill="#92400e">Xr2 = {res.xr2:.3f}</text>

  <!-- Скид Gs2 -->
  <line x1="730" y1="250" x2="825" y2="250" stroke="#d97706" stroke-width="2.5" marker-end="url(#arrow-amber2)"/>
  <text x="778" y="242" font-size="11" font-weight="700" text-anchor="middle" fill="#92400e">Gs2: {res.gs2:.2f}</text>

  <!-- Змішувач рециклів zmish2 -->
  <rect x="210" y="325" width="140" height="58" rx="10" fill="#ffedd5" stroke="#ea580c" stroke-width="2"/>
  <text x="280" y="351" font-size="12" font-weight="700" text-anchor="middle" fill="#7c2d12">Змішувач рециклів</text>
  <text x="280" y="369" font-size="11" text-anchor="middle" fill="#9a3412">Grr={res.grr:.2f}, Ckk={res.ckk:.1f}</text>

  <!-- Gr1 -> zmish2 -->
  <path d="M 420 280 L 420 345 L 355 345" fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arrow-amber2)"/>
  <text x="388" y="315" font-size="11" fill="#92400e">Gr1={res.gr1:.2f}</text>

  <!-- Gr2 -> zmish2 -->
  <path d="M 670 280 L 670 365 L 355 365" fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#arrow-amber2)"/>
  <text x="530" y="358" font-size="11" fill="#92400e">Gr2={res.gr2:.2f}</text>

  <!-- zmish2 -> вхідний змішувач -->
  <path d="M 210 354 L 195 354 L 195 160" fill="none" stroke="#ea580c" stroke-width="2.5" stroke-dasharray="6,4" marker-end="url(#arrow-amber2)"/>
</svg>
</div>
"""


def ro1_streams_df(res: RO1Result, flow_u: str, conc_u: str) -> pd.DataFrame:
    """Таблиця потоків ЗОУ-1."""
    rows = [
        ("Вихідна вода (Gi, Ci)", res.gi, res.ci, res.gi * res.ci),
        ("Перед мембраною (Gv, Cv)", res.gv, res.cv, res.gv * res.cv),
        ("Перміат (Gp, Cp)", res.gp, res.cp, res.gp * res.cp),
        ("Концентрат після мембрани (Gk, Ck)", res.gk, res.ck, res.gk * res.ck),
        ("Рецикл (Gr, Ck)", res.gr, res.ck, res.gr * res.ck),
        ("Скид концентрату (Gs, Ck)", res.gs, res.ck, res.gs * res.ck),
    ]
    return pd.DataFrame(
        rows,
        columns=["Потік", f"Витрата ({flow_u})", f"Концентрація ({conc_u})", "Сольове навантаження (G·C)"],
    )


def ro2_streams_df(res: RO2Result, flow_u: str, conc_u: str) -> pd.DataFrame:
    """Таблиця потоків ЗОУ-2."""
    rows = [
        ("Вихідна вода (Gii, Ci)", res.gii, res.ci, res.gii * res.ci),
        ("Перед 1-м ступенем (Gv, Cv1)", res.gv, res.cv1, res.gv * res.cv1),
        ("Перміат 1-го ступеня (Gp1, Cp1)", res.gp1, res.cp1, res.gp1 * res.cp1),
        ("Концентрат 1-го ступеня (Gk1, Ck1)", res.gk1, res.ck1, res.gk1 * res.ck1),
        ("Перміат 2-го ступеня — продукт (Gp2, Cp2)", res.gp2, res.cp2, res.gp2 * res.cp2),
        ("Концентрат 2-го ступеня (Gk2, Ck2)", res.gk2, res.ck2, res.gk2 * res.ck2),
        ("Рецикл 1-го ступеня (Gr1, Ck1)", res.gr1, res.ck1, res.gr1 * res.ck1),
        ("Скид 1-го ступеня (Gs1, Ck1)", res.gs1, res.ck1, res.gs1 * res.ck1),
        ("Рецикл 2-го ступеня (Gr2, Ck2)", res.gr2, res.ck2, res.gr2 * res.ck2),
        ("Скид 2-го ступеня (Gs2, Ck2)", res.gs2, res.ck2, res.gs2 * res.ck2),
        ("Сумарний рецикл (Grr, Ckk)", res.grr, res.ckk, res.grr * res.ckk),
    ]
    return pd.DataFrame(
        rows,
        columns=["Потік", f"Витрата ({flow_u})", f"Концентрація ({conc_u})", "Сольове навантаження (G·C)"],
    )


init_state()

st.title("💧 Розрахунок установок зворотного осмосу (ЗОУ-1 та ЗОУ-2)")
st.caption("Веб-інтерфейс на основі ітераційної моделі матеріального балансу з Google Colab.")

# --- Бічна панель з параметрами ---
with st.sidebar:
    st.header("⚙️ Загальні параметри")
    col_u1, col_u2 = st.columns(2)
    flow_unit = col_u1.text_input("Одиниця витрати", key="flow_unit")
    conc_unit = col_u2.text_input("Одиниця конц.", key="conc_unit")

    ci = st.number_input(
        f"Вихідна концентрація Ci ({conc_unit})",
        min_value=0.0,
        step=50.0,
        format="%.2f",
        key="ci",
    )
    gv = st.number_input(
        f"Витрата на вході в мембрану Gv ({flow_unit}, const)",
        min_value=0.1,
        step=10.0,
        format="%.2f",
        key="gv",
    )

    st.subheader("Мембрана (1-й ступінь)")
    xz1 = st.slider("Селективність Xz", min_value=0.500, max_value=0.999, step=0.001, format="%.3f", key="xz1")
    xp1 = st.slider("Вихід перміату за прохід Xp", min_value=0.05, max_value=0.90, step=0.01, format="%.2f", key="xp1")

    st.divider()
    st.subheader("🔁 Налаштування ітерацій")
    max_iter = st.number_input("Максимум ітерацій", min_value=1, max_value=5000, step=10, key="max_iter")
    stop_on_tol = st.checkbox("Зупиняти достроково за збіжністю (tol = 1e-9)", key="stop_on_tol")

    st.button("🔄 Скинути до значень з Colab", on_click=reset_to_colab_defaults, use_container_width=True)


tab_ro1, tab_ro2, tab_compare = st.tabs(
    ["1️⃣ Одноступенева (ЗОУ-1)", "2️⃣ Двоступенева (ЗОУ-2)", "📊 Порівняння схем"]
)

# === ВКЛАДКА 1: ЗОУ-1 ===
with tab_ro1:
    st.subheader("Параметри рециклу ЗОУ-1")
    ro1_xr = st.slider(
        "Частка рециклу концентрату Xr",
        min_value=0.0,
        max_value=0.99,
        step=0.01,
        format="%.2f",
        key="ro1_xr",
        help="Частка концентрату Gk, що повертається у вхідний змішувач (Gr = Gk · Xr).",
    )

    res1 = solve_ro1(
        ci=ci,
        gv=gv,
        xz=xz1,
        xp=xp1,
        xr=ro1_xr,
        max_iter=int(max_iter),
        stop_on_tol=stop_on_tol,
    )

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric(f"Перміат Gp ({flow_unit})", f"{res1.gp:.2f}", f"Вихід: {res1.system_recovery * 100:.1f}%")
    m2.metric(f"Конц. перміату Cp ({conc_unit})", f"{res1.cp:.3f}", f"Знесолення: {res1.salt_rejection_system * 100:.2f}%")
    m3.metric(f"Вихідна вода Gi ({flow_unit})", f"{res1.gi:.2f}")
    m4.metric(f"Концентрат Ck ({conc_unit})", f"{res1.ck:.2f}", f"×{res1.concentration_factor:.2f} від Ci")
    m5.metric("Мат. баланс (Δ)", f"{res1.delta:.2e}", "BBB is OK" if res1.balance_ok else "Перевірте збіжність")

    if not res1.balance_ok:
        st.warning("Нев'язка матеріального балансу перевищує 1e-4. Збільште кількість ітерацій.")

    st.markdown(render_ro1_svg(res1, flow_unit, conc_unit), unsafe_allow_html=True)

    c_left, c_right = st.columns([1.25, 1])
    with c_left:
        st.markdown("#### Таблиця потоків ЗОУ-1")
        df1 = ro1_streams_df(res1, flow_unit, conc_unit)
        st.dataframe(df1, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Завантажити таблицю ЗОУ-1 (CSV)",
            data=df1.to_csv(index=False).encode("utf-8-sig"),
            file_name="zou1_streams.csv",
            mime="text/csv",
        )

    with c_right:
        st.markdown("#### Збіжність Cv за ітераціями")
        conv_df1 = pd.DataFrame({"Ітерація": range(len(res1.cv_history)), f"Cv ({conc_unit})": res1.cv_history})
        st.line_chart(conv_df1, x="Ітерація", y=f"Cv ({conc_unit})", height=260)

    with st.expander("📈 Аналіз чутливості ЗОУ-1 від частки рециклу Xr"):
        xr_grid = [round(x * 0.05, 2) for x in range(0, 19)] + [0.95]
        sens_rows = []
        for x_val in xr_grid:
            r = solve_ro1(ci=ci, gv=gv, xz=xz1, xp=xp1, xr=x_val, max_iter=500, stop_on_tol=True)
            sens_rows.append(
                {
                    "Xr": x_val,
                    f"Cp ({conc_unit})": r.cp,
                    f"Ck ({conc_unit})": r.ck,
                    "Вихід системи (%)": r.system_recovery * 100,
                }
            )
        sens_df = pd.DataFrame(sens_rows)
        sc1, sc2 = st.columns(2)
        sc1.line_chart(sens_df, x="Xr", y=[f"Cp ({conc_unit})", f"Ck ({conc_unit})"], height=240)
        sc2.line_chart(sens_df, x="Xr", y="Вихід системи (%)", height=240)


# === ВКЛАДКА 2: ЗОУ-2 ===
with tab_ro2:
    st.subheader("Параметри 2-ступеневої установки ЗОУ-2")

    col_s2_toggle, _ = st.columns([1, 2])
    same_stage = col_s2_toggle.checkbox(
        "Параметри 2-го ступеня такі самі, як 1-го (Xz₂ = Xz₁, Xp₂ = Xp₁)",
        key="ro2_same_stage",
    )
    if not same_stage:
        c_z2, c_p2 = st.columns(2)
        xz2 = c_z2.slider("Селективність 2-го ступеня Xz₂", 0.500, 0.999, step=0.001, format="%.3f", key="ro2_xz2")
        xp2 = c_p2.slider("Вихід перміату 2-го ступеня Xp₂", 0.05, 0.90, step=0.01, format="%.2f", key="ro2_xp2")
    else:
        xz2, xp2 = xz1, xp1

    col_r1, col_r2, col_btn = st.columns([1, 1, 1.1])
    ro2_xr1 = col_r1.slider("Частка рециклу 1-го ступеня Xr₁", 0.0, 0.99, step=0.01, format="%.2f", key="ro2_xr1")
    ro2_xr2 = col_r2.slider("Частка рециклу 2-го ступеня Xr₂", 0.0, 0.99, step=0.005, format="%.4f", key="ro2_xr2")
    with col_btn:
        st.write("")
        st.write("")
        st.button(
            "🎯 Підібрати Xr₂ для умови Cv₁ = Ci",
            on_click=apply_auto_xr2,
            use_container_width=True,
            help="Знаходить точне значення Xr2, за якого концентрація перед 1-м ступенем Cv1 дорівнює Ci.",
        )

    if "xr2_solve_msg" in st.session_state:
        lvl, msg_text = st.session_state["xr2_solve_msg"]
        getattr(st, lvl)(msg_text)

    res2 = solve_ro2(
        ci=ci,
        gv=gv,
        xz1=xz1,
        xp1=xp1,
        xr1=ro2_xr1,
        xr2=ro2_xr2,
        xz2=xz2,
        xp2=xp2,
        max_iter=int(max_iter),
        stop_on_tol=stop_on_tol,
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric(f"Перміат Gp₂ ({flow_unit})", f"{res2.gp2:.2f}", f"Вихід: {res2.system_recovery * 100:.1f}%")
    k2.metric(f"Конц. перміату Cp₂ ({conc_unit})", f"{res2.cp2:.4f}", f"Знесолення: {res2.salt_rejection_system * 100:.4f}%")
    k3.metric(f"Умова Cv₁ vs Ci ({conc_unit})", f"{res2.cv1:.3f}", f"Δ(Cv₁-Ci): {res2.cv1_ci_diff:+.3f}")
    k4.metric(f"Вихідна вода Gii ({flow_unit})", f"{res2.gii:.2f}")
    k5.metric("Мат. баланс (Δ)", f"{res2.delta:.2e}", "BBB is OK" if res2.balance_ok else "Перевірте збіжність")

    if not res2.balance_ok:
        st.warning("Нев'язка матеріального балансу ЗОУ-2 перевищує 1e-4. Збільште кількість ітерацій.")

    st.markdown(render_ro2_svg(res2, flow_unit, conc_unit), unsafe_allow_html=True)

    c2_left, c2_right = st.columns([1.25, 1])
    with c2_left:
        st.markdown("#### Таблиця потоків ЗОУ-2")
        df2 = ro2_streams_df(res2, flow_unit, conc_unit)
        st.dataframe(df2, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Завантажити таблицю ЗОУ-2 (CSV)",
            data=df2.to_csv(index=False).encode("utf-8-sig"),
            file_name="zou2_streams.csv",
            mime="text/csv",
        )

    with c2_right:
        st.markdown("#### Збіжність Cv₁ за ітераціями")
        conv_df2 = pd.DataFrame({"Ітерація": range(len(res2.cv1_history)), f"Cv₁ ({conc_unit})": res2.cv1_history})
        st.line_chart(conv_df2, x="Ітерація", y=f"Cv₁ ({conc_unit})", height=260)


# === ВКЛАДКА 3: ПОРІВНЯННЯ ===
with tab_compare:
    st.subheader("Порівняння показників ЗОУ-1 та ЗОУ-2")
    comp_df = pd.DataFrame(
        [
            ("Витрата вихідної води (Gi / Gii)", f"{res1.gi:.2f} {flow_unit}", f"{res2.gii:.2f} {flow_unit}"),
            ("Витрата продуктового перміату", f"{res1.gp:.2f} {flow_unit}", f"{res2.gp2:.2f} {flow_unit}"),
            ("Загальний вихід перміату", f"{res1.system_recovery * 100:.2f} %", f"{res2.system_recovery * 100:.2f} %"),
            ("Концентрація перміату", f"{res1.cp:.4f} {conc_unit}", f"{res2.cp2:.4f} {conc_unit}"),
            ("Загальний ступінь знесолення", f"{res1.salt_rejection_system * 100:.3f} %", f"{res2.salt_rejection_system * 100:.4f} %"),
            ("Концентрація перед 1-м ступенем", f"{res1.cv:.2f} {conc_unit}", f"{res2.cv1:.2f} {conc_unit}"),
            ("Сумарний скид концентрату", f"{res1.gs:.2f} {flow_unit}", f"{res2.gs1 + res2.gs2:.2f} {flow_unit}"),
            ("Нев'язка мат. балансу (Δ)", f"{res1.delta:.2e}", f"{res2.delta:.2e}"),
        ],
        columns=["Показник", "ЗОУ-1 (одноступенева)", "ЗОУ-2 (двоступенева)"],
    )
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    st.info(
        f"За поточних параметрів ЗОУ-2 знижує солевміст перміату у **{res1.cp / res2.cp2:.1f}×** раза "
        f"(з {res1.cp:.3f} до {res2.cp2:.4f} {conc_unit}) при виході продукту {res2.gp2:.2f} {flow_unit}."
        if res2.cp2 > 0
        else "Концентрація перміату ЗОУ-2 дорівнює 0."
    )
