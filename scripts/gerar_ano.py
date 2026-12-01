"""
Gera o ano seguinte do calendario-b3.json a partir do calendário B3 da biblioteca bizdays.

- Nunca sobrescreve um ano que já está no arquivo (o oficial, conferido à mão, sempre vence).
- O ano gerado vem marcado como "provisorio": true e com a fonte "projeção"; um aviso (issue) pede para conferir
  com o Ofício Circular da B3.
- Uso: python scripts/gerar_ano.py [ANO] [--simular]
  Sem ANO = ano seguinte ao atual. --simular = só mostra o resultado, não grava.
Saída para o GitHub Actions: escreve "gerado=AAAA" em $GITHUB_OUTPUT quando gravou um ano novo.
"""
import datetime as dt
import json
import os
import sys

ARQ = os.path.join(os.path.dirname(__file__), "..", "calendario-b3.json")


def pascoa(ano):
    a = ano % 19; b = ano // 100; c = ano % 100; d = b // 4; e = b % 4
    f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19 * a + b - d - g + 15) % 30
    i = c // 4; k = c % 4; l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31; dia = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(ano, mes, dia)


def nomes(ano):
    p = pascoa(ano)
    n = {
        dt.date(ano, 1, 1): "Confraternização Universal",
        p - dt.timedelta(48): "Carnaval", p - dt.timedelta(47): "Carnaval",
        p - dt.timedelta(2): "Sexta-feira Santa",
        dt.date(ano, 4, 21): "Tiradentes", dt.date(ano, 5, 1): "Dia do Trabalho",
        p + dt.timedelta(60): "Corpus Christi",
        dt.date(ano, 9, 7): "Independência do Brasil", dt.date(ano, 10, 12): "Nossa Senhora Aparecida",
        dt.date(ano, 11, 2): "Finados", dt.date(ano, 11, 15): "Proclamação da República",
        dt.date(ano, 11, 20): "Consciência Negra",
        dt.date(ano, 12, 24): "Véspera de Natal", dt.date(ano, 12, 25): "Natal",
        dt.date(ano, 12, 31): "Véspera de Ano Novo",
    }
    return n, p - dt.timedelta(46)  # Quarta-feira de Cinzas


def gerar(ano, eh_dia_util):
    n, cinzas = nomes(ano)
    dias = []
    d = dt.date(ano, 1, 1)
    while d.year == ano:
        if d.weekday() < 5 and not eh_dia_util(d):
            nome = n.get(d)
            if nome is None and d.month == 12 and d.day >= 28:
                nome = "Último dia útil do ano"
            dias.append({"data": d.isoformat(), "nome": nome or "Feriado"})
        d += dt.timedelta(1)
    tardia = []
    if cinzas.weekday() < 5 and eh_dia_util(cinzas):
        tardia.append({"data": cinzas.isoformat(), "abre": "13:00", "nome": "Quarta-feira de Cinzas"})
    return {
        "fonte": "Projeção automática (biblioteca bizdays, calendário B3) — conferir com o Ofício Circular da B3",
        "provisorio": True,
        "semPregao": dias,
        "aberturaTardia": tardia,
    }


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    simular = "--simular" in sys.argv
    ano = int(args[0]) if args else dt.date.today().year + 1
    with open(ARQ, encoding="utf-8") as f:
        dados = json.load(f)
    if str(ano) in dados["anos"] and not simular:
        print(f"{ano} já está no calendário: nada a fazer.")
        return
    from bizdays import Calendar
    cal = Calendar.load(name="B3")
    if hasattr(cal, "isbizday"):
        util = lambda d: bool(cal.isbizday(d))
    else:  # versões que só têm a lista de feriados
        fer = {h if isinstance(h, dt.date) else dt.date.fromisoformat(str(h)[:10]) for h in cal.holidays}
        util = lambda d: d.weekday() < 5 and d not in fer
    novo = gerar(ano, util)
    if len(novo["semPregao"]) < 8:
        sys.exit(f"Só {len(novo['semPregao'])} dias sem pregão em {ano}: parece errado, não gravei.")
    print(json.dumps({str(ano): novo}, ensure_ascii=False, indent=2))
    if simular:
        return
    dados["anos"][str(ano)] = novo
    dados["atualizado"] = dt.date.today().isoformat()
    with open(ARQ, "w", encoding="utf-8") as f:
        f.write(json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"gerado={ano}\n")


if __name__ == "__main__":
    main()
