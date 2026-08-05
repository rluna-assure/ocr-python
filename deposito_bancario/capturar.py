import time

import cv2


def capturar_foto(ruta_salida: str, camara_index: int = 0, espera_segundos: int = 3) -> str:
    captura = cv2.VideoCapture(camara_index)
    if not captura.isOpened():
        raise RuntimeError(
            "No se pudo acceder a la cámara. En macOS: Ajustes del Sistema > "
            "Privacidad y Seguridad > Cámara, y habilitar el acceso para la app "
            "desde donde corres este script (ej. Terminal/iTerm)."
        )

    # Descarta los primeros frames: la mayoría de las webcams tardan un
    # instante en ajustar exposición/foco automático.
    for _ in range(10):
        captura.read()

    for i in range(espera_segundos, 0, -1):
        print(f"Sacando foto en {i}...")
        time.sleep(1)

    ok, frame = captura.read()
    captura.release()

    if not ok:
        raise RuntimeError("No se pudo capturar el frame de la cámara.")

    cv2.imwrite(ruta_salida, frame)
    print(f"Foto guardada en {ruta_salida}")
    return ruta_salida


if __name__ == "__main__":
    capturar_foto("tests/fixtures/comprobante_capturado.png")
