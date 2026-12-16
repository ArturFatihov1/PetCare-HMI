import fitz
p = r"C:\Users\Artur\Desktop\Лаба1\ЛАБОРАТОРНАЯ РАБОТА №1.pdf"
doc = fitz.open(p)
for i, page in enumerate(doc):
    print(f"--- page {i+1} ---")
    print(page.get_text())
