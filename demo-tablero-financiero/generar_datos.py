"""Genera los datos FICTICIOS del tablero de demostración.

Nada aquí proviene de una copropiedad real: unidades, proveedores y cifras se simulan
con una semilla fija. La contabilidad es de partida doble, así que el balance cuadra
por construcción (Activo = Pasivo + Patrimonio) y el flujo de caja reconcilia con el
efectivo del balance.

Uso: python generar_datos.py  -> escribe datos.json
"""
import json, math, random
from pathlib import Path

random.seed(20261212)
MESES = [f"{a}-{m:02d}" for a in (2025, 2026) for m in range(1, 13)][:22]  # ene-2025 a oct-2026
N_UNID = 240
CUOTA = {2025: 462_000, 2026: 498_000}           # cuota ordinaria mensual por unidad
TASA_MORA = 0.015                                  # interés de mora mensual sobre saldo vencido

# ---------------- Unidades: perfil de pago -----------------
torres = ["T1", "T2", "T3", "T4"]
unidades = []
for i in range(N_UNID):
    t = torres[i // 60]
    piso = (i % 60) // 6 + 1
    apto = f"{t}-{piso}{(i % 6) + 1:02d}"
    r = random.random()
    if r < 0.70:   perfil = ("puntual", 0.97)
    elif r < 0.88: perfil = ("irregular", 0.72)
    elif r < 0.975: perfil = ("moroso", 0.40)
    else:          perfil = ("crítico", 0.08)
    saldo0 = 0
    if perfil[0] == "irregular": saldo0 = CUOTA[2025] * random.randint(0, 2)
    if perfil[0] == "moroso":    saldo0 = CUOTA[2025] * random.randint(2, 5)
    if perfil[0] == "crítico":   saldo0 = CUOTA[2025] * random.randint(5, 10)
    unidades.append({"id": apto, "perfil": perfil[0], "p": perfil[1],
                     "saldo": saldo0, "edad": [0, 0, 0, 0]})  # edad: 0-30, 31-60, 61-90, >90

# ---------------- Gastos: rubros, presupuesto y proveedores ficticios -----------------
RUBROS = {
    # rubro: (gasto mensual base 2025, crecimiento 2026, volatilidad, proveedor ficticio)
    "Vigilancia":                 (26_500_000, 0.09, 0.02, "Proveedor V-01 (vigilancia)"),
    "Aseo y personal operativo":  (17_800_000, 0.10, 0.04, "Proveedor A-02 (aseo)"),
    "Energía zonas comunes":      (29_000_000, 0.22, 0.08, "Comercializador de energía"),
    "Acueducto":                  (2_600_000, 0.06, 0.10, "Empresa de acueducto"),
    "Mantenimiento":              (13_500_000, 0.08, 0.30, "Proveedor M-03 (mantenimiento)"),
    "Administración y honorarios":(8_000_000, 0.07, 0.00, "Administración delegada"),
    "Seguros":                    (1_900_000, 0.05, 0.00, "Aseguradora"),
    "Otros gastos":               (3_600_000, 0.05, 0.35, "Varios"),
}
PPTO = {}  # presupuesto anual por rubro, aprobado "en asamblea" (ficticio)
for r, (base, g, _, _) in RUBROS.items():
    PPTO[(2025, r)] = round(base * 12 * 1.02, -5)
    PPTO[(2026, r)] = round(base * 12 * (1 + g * 0.6), -5)   # se presupuestó por debajo del crecimiento real

def gasto_mes(r, k, mes):
    base, g, vol, _ = RUBROS[r]
    a = int(mes[:4]); m = int(mes[5:])
    nivel = base * (1 + g) ** ((a - 2025) + (m - 1) / 12)
    if r == "Energía zonas comunes": nivel *= 1 + 0.06 * math.sin((m - 3) / 12 * 2 * math.pi)
    return max(0.0, random.gauss(nivel, nivel * vol))

# ---------------- Simulación contable mensual (partida doble) -----------------
efectivo = 58_000_000.0
cxp = 92_000_000.0
anticipos_prov = 1_200_000.0
cartera = sum(u["saldo"] for u in unidades if u["saldo"] > 0)
intereses_dif = cartera * 0.06       # intereses de mora causados aún no recaudados (pasivo diferido)
int_cobrar = intereses_dif            # su contrapartida en el activo: intereses por cobrar
anticipos_cop = 0.0
fondo_imprev = 0.0
excedentes = efectivo + cartera + int_cobrar + anticipos_prov - cxp - intereses_dif - anticipos_cop
resultado = 0.0
for u in unidades:   # la deuda inicial se reparte en edades
    s = u["saldo"]; q = CUOTA[2025]
    u["edad"] = [min(s, q), min(max(s - q, 0), q), min(max(s - 2*q, 0), q), max(s - 3*q, 0)]

out = {"meses": MESES, "rubros": list(RUBROS), "esf": [], "er": [], "flujo": [], "cartera_edad": [],
       "gasto_rubro": [], "ppto": {}, "pagos": [], "unidades_corte": {}}
pagos_hist = []

for idx, mes in enumerate(MESES):
    a = int(mes[:4]); m = int(mes[5:])
    if m == 1 and idx > 0:   # cierre anual: el resultado pasa a excedentes
        excedentes += resultado; resultado = 0.0
    q = CUOTA[a]
    facturado = q * N_UNID
    # Recaudo por unidad (estacionalidad: diciembre y enero más flojos)
    estac = {1: -0.08, 2: -0.03, 6: -0.02, 12: -0.07}.get(m, 0.0)
    recaudo = 0.0; mora = 0.0
    for u in unidades:
        venc = u["edad"][1] + u["edad"][2] + u["edad"][3]
        int_m = venc * TASA_MORA
        mora += int_m
        # envejece la deuda y suma la cuota nueva
        e = u["edad"]
        u["edad"] = [q, e[0], e[1], e[2] + e[3]]
        deuda = sum(u["edad"]) + 0.0
        p = min(0.995, max(0.0, u["p"] + estac + random.gauss(0, 0.05)))
        pago = 0.0
        if random.random() < p:
            pago = deuda if u["perfil"] in ("puntual", "irregular") else q * random.choice([1, 1, 2])
            if u["perfil"] == "puntual" and random.random() < 0.04: pago += q  # paga por adelantado
        elif u["perfil"] == "crítico" and random.random() < 0.05:
            pago = q * random.randint(3, 6)   # acuerdo de pago esporádico
        recaudo += pago
        # el pago cancela primero lo más antiguo
        rest = pago + u.get("anticipo", 0)    # el saldo a favor del mes anterior también abona
        for j in (3, 2, 1, 0):
            c = min(rest, u["edad"][j]); u["edad"][j] -= c; rest -= c
        u["saldo"] = sum(u["edad"]) - rest       # rest > 0 = anticipo
        u["anticipo"] = rest
    cartera_n = sum(sum(u["edad"]) for u in unidades)
    anticipos_cop_n = sum(u.get("anticipo", 0) for u in unidades)
    # intereses de mora: se causan como ingreso diferido; se reconocen al recaudarse (proporción)
    int_recaudados = intereses_dif * 0.08
    intereses_dif = intereses_dif + mora - int_recaudados
    int_cobrar = int_cobrar + mora - int_recaudados
    # Asientos: facturación y recaudo
    # Dr Cartera facturado / Cr Ingresos;  Dr Efectivo recaudo / Cr Cartera (y anticipos)
    # La diferencia de cartera ya la calcula el detalle por unidad:
    #   cartera_n - cartera = facturado - (recaudo - (anticipos_cop_n - anticipos_cop))
    efectivo += recaudo + int_recaudados
    cartera_mov = facturado - recaudo + (anticipos_cop_n - anticipos_cop)
    cartera += cartera_mov
    assert abs(cartera - cartera_n) < 1, (mes, cartera, cartera_n)
    anticipos_cop = anticipos_cop_n
    # Gastos causados
    g = {r: gasto_mes(r, None, mes) for r in RUBROS}
    if mes == "2026-05": g["Mantenimiento"] *= 2.6     # anomalía inyectada: reparación mayor
    gasto = sum(g.values())
    cxp += gasto
    fondo = facturado * 0.01              # fondo de imprevistos (1 % de las cuotas, Ley 675 de 2001)
    ingresos = facturado + int_recaudados
    res_mes = ingresos - gasto
    resultado += res_mes - fondo
    fondo_imprev += fondo
    # Pagos a proveedores: lo que permita la caja, dejando un colchón mínimo
    colchon = 18_000_000
    objetivo = cxp * random.uniform(0.42, 0.60)
    pagos = max(0.0, min(objetivo, efectivo - colchon))
    # anticipo a proveedores esporádico
    ant = 0.0
    if random.random() < 0.25:
        ant = random.choice([2_000_000, 3_500_000, 5_000_000]); ant = min(ant, max(0, efectivo - pagos - colchon))
    efectivo -= pagos + ant
    cxp -= pagos
    anticipos_prov += ant
    legal = anticipos_prov * 0.5 if random.random() < 0.5 else 0  # se legalizan anticipos contra CxP
    anticipos_prov -= legal; cxp -= legal
    # Detalle de pagos (para detectar duplicados)
    restante = pagos
    rub_ord = sorted(RUBROS, key=lambda r: -g[r])
    for r in rub_ord:
        if restante <= 0: break
        v = min(restante, round(g[r] * random.uniform(0.8, 1.05), -3))
        pagos_hist.append({"mes": mes, "proveedor": RUBROS[r][3], "rubro": r, "valor": v})
        restante -= v
    if restante > 1000:
        pagos_hist.append({"mes": mes, "proveedor": "Pagos menores", "rubro": "Otros gastos", "valor": round(restante, -3)})
    if mes == "2026-08":   # anomalía inyectada: pago duplicado
        dup = next(p for p in pagos_hist if p["mes"] == mes and p["rubro"] == "Mantenimiento")
        pagos_hist.append(dict(dup))
        efectivo -= dup["valor"]; anticipos_prov += dup["valor"]   # queda como saldo a favor por recuperar

    activo = efectivo + cartera + int_cobrar + anticipos_prov
    pasivo = cxp + anticipos_cop + intereses_dif
    patrimonio = excedentes + fondo_imprev + resultado
    assert abs(activo - pasivo - patrimonio) < 5, (mes, activo - pasivo - patrimonio)

    out["esf"].append({"Efectivo": efectivo, "Cartera de copropietarios": cartera, "Intereses de mora por cobrar": int_cobrar,
                       "Anticipos a proveedores": anticipos_prov,
                       "Proveedores y cuentas por pagar": cxp, "Anticipos de copropietarios": anticipos_cop,
                       "Intereses de mora diferidos": intereses_dif,
                       "Excedentes de ejercicios anteriores": excedentes, "Fondo de imprevistos": fondo_imprev,
                       "Resultado del ejercicio": resultado})
    out["er"].append({"Cuotas de administración": facturado, "Intereses de mora recaudados": int_recaudados,
                      **{r: g[r] for r in RUBROS}, "Apropiación fondo de imprevistos": fondo})
    out["flujo"].append({"Recaudo de cuotas": recaudo, "Intereses recaudados": int_recaudados,
                         "Pagos a proveedores": -pagos, "Anticipos a proveedores": -ant
                                                       - (dup["valor"] if mes == "2026-08" else 0),
                         "saldo_final": efectivo})
    out["cartera_edad"].append([sum(u["edad"][j] for u in unidades) for j in range(4)])
    out["facturado"] = out.get("facturado", []) + [facturado]
    out["recaudo"] = out.get("recaudo", []) + [recaudo]

out["ppto"] = {str(a): {r: PPTO[(a, r)] for r in RUBROS} for a in (2025, 2026)}
out["pagos"] = pagos_hist
# Detalle por unidad al último corte (solo identificadores ficticios)
out["unidades"] = sorted([{"unidad": u["id"], "saldo": round(sum(u["edad"])), "edad": [round(x) for x in u["edad"]]}
                          for u in unidades if sum(u["edad"]) > 0], key=lambda x: -x["saldo"])
out["n_unidades"] = N_UNID
out["cuota"] = CUOTA

def redondear(o):
    if isinstance(o, float): return round(o)
    if isinstance(o, list): return [redondear(x) for x in o]
    if isinstance(o, dict): return {k: redondear(v) for k, v in o.items()}
    return o
Path(__file__).with_name("datos.json").write_text(json.dumps(redondear(out), ensure_ascii=False), encoding="utf-8")
print("ok", len(MESES), "meses;", len(pagos_hist), "pagos;", len(out["unidades"]), "unidades con saldo")
