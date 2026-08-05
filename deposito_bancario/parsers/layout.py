from ocr_engines.base import Palabra


def agrupar_en_filas(palabras: list[Palabra], tolerancia_y: int = 8) -> list[list[Palabra]]:
    """Agrupa palabras que están a la misma altura (mismo renglón visual)."""
    ordenadas = sorted(palabras, key=lambda p: p.bbox[1])
    filas: list[list[Palabra]] = []

    for palabra in ordenadas:
        y_centro = (palabra.bbox[1] + palabra.bbox[3]) / 2
        fila_encontrada = None
        for fila in filas:
            y_centro_fila = sum((p.bbox[1] + p.bbox[3]) / 2 for p in fila) / len(fila)
            if abs(y_centro - y_centro_fila) <= tolerancia_y:
                fila_encontrada = fila
                break
        if fila_encontrada is not None:
            fila_encontrada.append(palabra)
        else:
            filas.append([palabra])

    for fila in filas:
        fila.sort(key=lambda p: p.bbox[0])
    filas.sort(key=lambda fila: fila[0].bbox[1])
    return filas


def extraer_pares_etiqueta_valor(
    palabras: list[Palabra], columna_valor_x: int = 100
) -> dict[str, str]:
    """
    Empareja etiqueta -> valor asumiendo un layout de 2 columnas: todo lo que
    empieza antes de `columna_valor_x` es etiqueta, lo que empieza después es
    el valor. Filas sin ambas partes se descartan, salvo las que solo tienen
    valor (sin etiqueta): esas se tratan como continuación de un valor largo
    que se cortó en 2 líneas (ej. un nombre completo) y se concatenan a la
    última etiqueta encontrada.
    """
    pares: dict[str, str] = {}
    ultima_etiqueta: str | None = None

    for fila in agrupar_en_filas(palabras):
        etiqueta = " ".join(p.texto for p in fila if p.bbox[0] < columna_valor_x).strip()
        valor = " ".join(p.texto for p in fila if p.bbox[0] >= columna_valor_x).strip()

        if etiqueta and valor:
            pares[etiqueta] = valor
            ultima_etiqueta = etiqueta
        elif valor and not etiqueta and ultima_etiqueta is not None:
            pares[ultima_etiqueta] = f"{pares[ultima_etiqueta]} {valor}".strip()

    return pares
