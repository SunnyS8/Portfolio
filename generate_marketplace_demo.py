from math import ceil
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side


OUTPUT = Path(__file__).parent / "assets" / "marketplace-demo.xlsx"
ITEMS = [
    ("HD-101", "Мини-суккулент в кашпо", 990, 360, 18, 42, 12, 0.15, 115, 70, 14),
    ("HD-102", "Монстера искусственная, 60 см", 2490, 940, 14, 20, 6, 0.15, 170, 140, 21),
    ("HD-103", "Ампельная зелень, 80 см", 1290, 430, 6, 27, 8, 0.15, 135, 95, 14),
    ("HD-104", "Фикус искусственный, 120 см", 5990, 2600, 3, 8, 2, 0.15, 270, 350, 21),
    ("HD-105", "Керамическое кашпо, малое", 1490, 530, 32, 8, 1, 0.15, 140, 160, 14),
    ("HD-106", "Настенное кашпо с полкой", 3290, 1450, 24, 5, 1, 0.15, 220, 250, 14),
    ("HD-107", "Эвкалиптовая гирлянда", 890, 280, 0, 12, 1, 0.15, 100, 100, 14),
    ("HD-108", "Букет сухоцветов", 1790, 650, 48, 2, 0, 0.15, 180, 80, 14),
    ("HD-109", "Мини-ваза", 690, 300, 0, 0, 0, 0.15, 100, 90, 14),
    ("HD-110", "Бонсай настольный", 3990, 1700, 4, 21, 9, 0.15, 240, 300, 14),
    ("HD-111", "Декоративная трава, набор", 1090, 390, 12, 0, 0, 0.15, 120, 95, 14),
    ("HD-112", "Напольное кашпо, большое", 2290, 990, 8, 10, 3, 0.15, 180, 130, 14),
]

NAVY = "17365D"
BLUE = "D9EAF7"
GRAY = "666666"
WHITE = "FFFFFF"
THIN = Side(style="thin", color="D9E1F2")


def build_workbook():
    workbook = Workbook()
    notes = workbook.active
    notes.title = "Памятка"
    summary = workbook.create_sheet("Сводка")
    source = workbook.create_sheet("Вводные данные")
    analysis = workbook.create_sheet("Анализ SKU")

    notes["A1"] = "Учебный кейс: аналитика продаж и остатков для маркетплейса"
    notes["A1"].font = Font(size=16, bold=True, color=WHITE)
    notes["A1"].fill = PatternFill("solid", fgColor=NAVY)
    notes.merge_cells("A1:F1")
    note_rows = [
        ("Важно", "Учебная симуляция. Все товары, продажи, остатки, цены, себестоимость, комиссии, логистика и рекламные расходы придуманы. Это не данные реального магазина и не тарифы Wildberries/Ozon."),
        ("Период", "30 дней продаж; последние 7 дней используются для оценки недавнего темпа."),
        ("Плановый спрос", "Для оценки запаса взят больший из двух темпов: продажи за 30 дней / 30 или продажи за 7 дней / 7. Это простое консервативное приближение, не полноценный прогноз сезонности."),
        ("Риск дефицита", "Запас меньше или равен плановому спросу за срок поставки + 7 дней страхового запаса. Срок поставки указан отдельно по каждому SKU."),
        ("Пополнение", "Целевой запас = плановый спрос × (срок поставки + 7 дней). Количество к пополнению = целевой запас минус остаток, но не меньше нуля."),
        ("Неликвид-кандидат", "Есть остаток, но за последние 30 дней не было продаж. Перед выводом или уценкой нужно проверить карточку, цену, наличие товара и более длинную историю."),
        ("Маржинальный доход", "Цена − себестоимость − условная комиссия − логистика/обработка − реклама на заказ. Это упрощённый доход до налогов, хранения, возвратов, скидок, штрафов, постоянных расходов и прочих удержаний."),
        ("Ограничение", "Для реального решения замените учебные вводные фактической выгрузкой и действующими условиями конкретной площадки, проверьте определения метрик и расчёт возвратов/комиссий."),
    ]
    for row_number, (label, text) in enumerate(note_rows, 3):
        notes.cell(row_number, 1, label).font = Font(bold=True, color=NAVY)
        notes.cell(row_number, 1).fill = PatternFill("solid", fgColor=BLUE)
        notes.cell(row_number, 2, text).alignment = Alignment(wrap_text=True, vertical="top")
        notes.merge_cells(start_row=row_number, start_column=2, end_row=row_number, end_column=6)
        notes.row_dimensions[row_number].height = 48
    notes.column_dimensions["A"].width = 25
    for column in "BCDEF":
        notes.column_dimensions[column].width = 22

    source_headers = [
        "SKU", "Товар", "Цена продажи, ₽", "Себестоимость, ₽", "Остаток, шт",
        "Продажи за 30 дней, шт", "Продажи за 7 дней, шт", "Условная комиссия, %",
        "Логистика и обработка, ₽/заказ", "Реклама, ₽/заказ", "Срок поставки, дней",
    ]
    source["A1"] = "Вводные данные (синтетическая выборка)"
    source["A1"].font = Font(size=14, bold=True, color=WHITE)
    source["A1"].fill = PatternFill("solid", fgColor=NAVY)
    source.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(source_headers))
    source["A2"] = "Все значения вымышлены; ставка комиссии и расходы заданы только для учебного примера."
    source.merge_cells("A2:K2")
    source["A2"].font = Font(italic=True, color=GRAY)
    for column, header in enumerate(source_headers, 1):
        cell = source.cell(5, column, header)
        cell.font = Font(bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for row_number, item in enumerate(ITEMS, 6):
        for column, value in enumerate(item, 1):
            source.cell(row_number, column, value)
        source.cell(row_number, 8).number_format = "0%"
    source.freeze_panes = "A6"
    source.auto_filter.ref = f"A5:K{5 + len(ITEMS)}"
    source.row_dimensions[5].height = 42
    source_widths = [13, 37, 17, 20, 14, 22, 22, 19, 28, 19, 21]
    for column, width in enumerate(source_widths, 1):
        source.column_dimensions[chr(64 + column)].width = width

    analysis_headers = [
        "SKU", "Товар", "Цена, ₽", "Себестоимость, ₽", "Остаток, шт",
        "Продажи 30д, шт", "Плановый спрос, шт/день", "Запас, дней",
        "Порог запаса, шт", "К пополнению, шт", "Маржинальный доход, ₽/заказ",
        "Маржа, %", "Стоимость остатка, ₽", "Сигнал", "Рекомендуемый следующий шаг",
    ]
    analysis["A1"] = "Расчёт по SKU"
    analysis["A1"].font = Font(size=14, bold=True, color=WHITE)
    analysis["A1"].fill = PatternFill("solid", fgColor=NAVY)
    analysis.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(analysis_headers))
    analysis["A2"] = "Расчёты формульные; исходные допущения находятся на листе «Вводные данные»."
    analysis.merge_cells("A2:O2")
    analysis["A2"].font = Font(italic=True, color=GRAY)
    for column, header in enumerate(analysis_headers, 1):
        cell = analysis.cell(5, column, header)
        cell.font = Font(bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(wrap_text=True, vertical="center")

    for row_number in range(6, 6 + len(ITEMS)):
        source_ref = f"'Вводные данные'!"
        formulas = {
            1: f"={source_ref}A{row_number}",
            2: f"={source_ref}B{row_number}",
            3: f"={source_ref}C{row_number}",
            4: f"={source_ref}D{row_number}",
            5: f"={source_ref}E{row_number}",
            6: f"={source_ref}F{row_number}",
            7: f"=MAX(F{row_number}/30,{source_ref}G{row_number}/7)",
            8: f'=IF(G{row_number}=0,"—",ROUND(E{row_number}/G{row_number},1))',
            9: f"=ROUNDUP(ROUND(G{row_number}*({source_ref}K{row_number}+7),6),0)",
            10: f"=IF(G{row_number}=0,0,MAX(I{row_number}-E{row_number},0))",
            11: f"=C{row_number}-D{row_number}-C{row_number}*{source_ref}H{row_number}-{source_ref}I{row_number}-{source_ref}J{row_number}",
            12: f"=IFERROR(K{row_number}/C{row_number},0)",
            13: f"=D{row_number}*E{row_number}",
            14: (
                f'=IF(AND(F{row_number}=0,E{row_number}>0),"НЕТ ПРОДАЖ 30 ДНЕЙ",'
                f'IF(AND(F{row_number}=0,E{row_number}=0),"НЕТ ИСТОРИИ СПРОСА",'
                f'IF(E{row_number}=0,"ДЕФИЦИТ",'
                f'IF(H{row_number}<={source_ref}K{row_number}+7,"РИСК ДЕФИЦИТА",'
                f'IF(L{row_number}<15%,"НИЗКАЯ МАРЖА",'
                f'IF(H{row_number}>90,"ИЗБЫТОК ЗАПАСА","НОРМА"))))))'
            ),
            15: (
                f'=IF(N{row_number}="ДЕФИЦИТ","Проверить наличие/поставку; оценить срочное пополнение",'
                f'IF(N{row_number}="РИСК ДЕФИЦИТА","Сверить спрос и срок поставки; подтвердить заказ",'
                f'IF(N{row_number}="НЕТ ПРОДАЖ 30 ДНЕЙ","Проверить карточку и цену; тестировать промо/уценку, закупку ограничить",'
                f'IF(N{row_number}="НЕТ ИСТОРИИ СПРОСА","Не пополнять до теста спроса",'
                f'IF(N{row_number}="НИЗКАЯ МАРЖА","Проверить цену, рекламу и переменные расходы",'
                f'IF(N{row_number}="ИЗБЫТОК ЗАПАСА","Сократить закупку; проверить промо/перераспределение",'
                f'"Оставить в плане и пересчитать в следующем периоде"))))))'
            ),
        }
        for column, formula in formulas.items():
            analysis.cell(row_number, column, formula)
        for column in (3, 4, 11, 13):
            analysis.cell(row_number, column).number_format = "#,##0.00;[Red]-#,##0.00"
        analysis.cell(row_number, 7).number_format = "0.00"
        analysis.cell(row_number, 8).number_format = "0.0"
        analysis.cell(row_number, 12).number_format = "0.0%"
        for column in range(1, len(analysis_headers) + 1):
            analysis.cell(row_number, column).alignment = Alignment(
                vertical="top", wrap_text=column in (2, 14, 15)
            )

    analysis.freeze_panes = "A6"
    analysis.auto_filter.ref = f"A5:O{5 + len(ITEMS)}"
    analysis.row_dimensions[5].height = 46
    analysis_widths = [13, 34, 14, 19, 13, 16, 22, 15, 18, 16, 25, 12, 21, 25, 53]
    for column, width in enumerate(analysis_widths, 1):
        analysis.column_dimensions[chr(64 + column)].width = width
    analysis.conditional_formatting.add(
        f"L6:L{5 + len(ITEMS)}",
        ColorScaleRule(
            start_type="min", start_color="F8696B",
            mid_type="percentile", mid_value=50, mid_color="FFEB84",
            end_type="max", end_color="63BE7B",
        ),
    )
    signal_fills = {
        "ДЕФИЦИТ": "F4CCCC",
        "РИСК ДЕФИЦИТА": "FCE4D6",
        "НЕТ ПРОДАЖ 30 ДНЕЙ": "FFF2CC",
        "ИЗБЫТОК ЗАПАСА": "D9EAF7",
        "НИЗКАЯ МАРЖА": "F4CCCC",
    }
    for signal, color in signal_fills.items():
        analysis.conditional_formatting.add(
            f"N6:N{5 + len(ITEMS)}",
            CellIsRule(
                operator="equal",
                formula=[f'"{signal}"'],
                fill=PatternFill("solid", fgColor=color),
            ),
        )

    summary["A1"] = "Ключевые выводы"
    summary["A1"].font = Font(size=16, bold=True, color=WHITE)
    summary["A1"].fill = PatternFill("solid", fgColor=NAVY)
    summary.merge_cells("A1:D1")
    summary["A2"] = "Учебная симуляция, не реальные показатели продавца или площадок."
    summary.merge_cells("A2:D2")
    summary["A2"].font = Font(italic=True, color=GRAY)
    last_row = 5 + len(ITEMS)
    summary_rows = [
        ("SKU в выборке", f"=COUNTA('Анализ SKU'!A6:A{last_row})"),
        ("Продано за 30 дней, шт", f"=SUM('Анализ SKU'!F6:F{last_row})"),
        ("Остаток, шт", f"=SUM('Анализ SKU'!E6:E{last_row})"),
        (
            "Дефицит / риск дефицита, SKU",
            f'=COUNTIF(\'Анализ SKU\'!N6:N{last_row},"ДЕФИЦИТ")+COUNTIF(\'Анализ SKU\'!N6:N{last_row},"РИСК ДЕФИЦИТА")',
        ),
        (
            "Нет продаж 30 дней при остатке, SKU",
            f'=COUNTIF(\'Анализ SKU\'!N6:N{last_row},"НЕТ ПРОДАЖ 30 ДНЕЙ")',
        ),
        ("Стоимость текущего остатка, ₽", f"=SUM('Анализ SKU'!M6:M{last_row})"),
    ]
    for row_number, (label, formula) in enumerate(summary_rows, 4):
        summary.cell(row_number, 1, label).font = Font(bold=True, color=NAVY)
        summary.cell(row_number, 1).fill = PatternFill("solid", fgColor=BLUE)
        summary.cell(row_number, 2, formula)
    summary["A12"] = "Как читать"
    summary["A12"].font = Font(bold=True, color=NAVY)
    summary["A13"] = "Приоритет проверки: дефицит → риск дефицита → товары без продаж/излишек → маржа. Сигналы — повод проверить данные и контекст, а не автоматическое решение."
    summary.merge_cells("A13:D14")
    summary["A13"].alignment = Alignment(wrap_text=True, vertical="top")
    summary.column_dimensions["A"].width = 42
    summary.column_dimensions["B"].width = 56
    summary.column_dimensions["C"].width = 20
    summary.column_dimensions["D"].width = 20

    for sheet in workbook.worksheets:
        sheet.sheet_view.showGridLines = False
        for row in sheet.iter_rows():
            for cell in row:
                if cell.value is not None and cell.row not in (1, 5):
                    cell.border = Border(bottom=THIN)

    workbook.calculation.fullCalcOnLoad = True
    workbook.calculation.forceFullCalc = True
    workbook.calculation.calcMode = "auto"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT)


def verify_sample():
    results = []
    for sku, _name, price, cost, stock, sales_30, sales_7, fee, logistics, ads, lead in ITEMS:
        daily_demand = max(sales_30 / 30, sales_7 / 7)
        cover = stock / daily_demand if daily_demand else None
        target_stock = ceil(round(daily_demand * (lead + 7), 6))
        reorder = max(target_stock - stock, 0) if daily_demand else 0
        contribution = price - cost - price * fee - logistics - ads
        if sales_30 == 0 and stock > 0:
            signal = "НЕТ ПРОДАЖ 30 ДНЕЙ"
        elif sales_30 == 0:
            signal = "НЕТ ИСТОРИИ СПРОСА"
        elif stock == 0:
            signal = "ДЕФИЦИТ"
        elif cover <= lead + 7:
            signal = "РИСК ДЕФИЦИТА"
        elif contribution / price < 0.15:
            signal = "НИЗКАЯ МАРЖА"
        elif cover > 90:
            signal = "ИЗБЫТОК ЗАПАСА"
        else:
            signal = "НОРМА"
        results.append((sku, signal, cover, reorder, contribution, stock * cost))

    assert len(ITEMS) == 12
    assert sum(item[5] for item in ITEMS) == 155
    assert sum(item[4] for item in ITEMS) == 169
    assert sum(result[1] in ("ДЕФИЦИТ", "РИСК ДЕФИЦИТА") for result in results) == 7
    assert sum(result[1] == "НЕТ ПРОДАЖ 30 ДНЕЙ" for result in results) == 1
    assert sum(result[5] for result in results) == 132_380
    assert sum(result[3] for result in results) == 84

    check = load_workbook(OUTPUT, data_only=False, read_only=True)
    assert check.sheetnames == ["Памятка", "Сводка", "Вводные данные", "Анализ SKU"]
    assert check["Анализ SKU"]["O6"].data_type == "f"
    assert check["Вводные данные"].max_row == 5 + len(ITEMS)
    for row_number in range(6, 6 + len(ITEMS)):
        for column in ("I", "N", "O"):
            formula = check["Анализ SKU"][f"{column}{row_number}"].value
            depth = 0
            in_string = False
            index = 0
            while index < len(formula):
                char = formula[index]
                if char == '"':
                    if in_string and index + 1 < len(formula) and formula[index + 1] == '"':
                        index += 1
                    else:
                        in_string = not in_string
                elif not in_string and char == "(":
                    depth += 1
                elif not in_string and char == ")":
                    depth -= 1
                if depth < 0:
                    raise ValueError(f"Unbalanced formula in {column}{row_number}")
                index += 1
            if depth or in_string:
                raise ValueError(f"Unbalanced formula in {column}{row_number}")
    print(f"Workbook: {OUTPUT} ({OUTPUT.stat().st_size} bytes)")
    for result in results:
        print(" | ".join(str(value) for value in result))
    print(
        "Summary:",
        {
            "sku": len(ITEMS),
            "sold_30d": sum(item[5] for item in ITEMS),
            "stock_units": sum(item[4] for item in ITEMS),
            "stockout_or_risk": sum(
                result[1] in ("ДЕФИЦИТ", "РИСК ДЕФИЦИТА") for result in results
            ),
            "no_sales_with_stock": sum(
                result[1] == "НЕТ ПРОДАЖ 30 ДНЕЙ" for result in results
            ),
            "stock_cost": sum(result[5] for result in results),
        },
    )


if __name__ == "__main__":
    build_workbook()
    verify_sample()
