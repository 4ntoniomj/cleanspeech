import whisper
import sys
import os
import subprocess

# Comprobamos que haya parametros y si no le damos valor.
if len(sys.argv) == 1:
    print("[!] Recuerde que puede pasar parametros al script")
    print("[!] El primero la ruta origen del archivo")
    print("[!] El segundo el idioma")

# Intentamos guardar valor y si no existe evitamos error
try:
    origen = sys.argv[1]
except IndexError:
    origen = ""

try:
    idioma = sys.argv[2]
except IndexError:
    idioma = ""

if not origen:
    origen = "video.mp4"

if not idioma:
    idioma = "es"

# Cargar el modelo (opciones: "tiny", "base", "small", "medium", "large")
modelo = whisper.load_model("base")

archivo_salida = "./output/transcripcion.txt"

# Guardamos en "resultado" la transcripcion completa
print("[+] Transcribiendo el video o audio...")
resultado = modelo.transcribe(origen, language=idioma, fp16=False)
segmentos = resultado["segments"]

# Declaramos i que lo usaremos para comprobar si es la primera iteración
todo = []

segmentos_agrupados = []
margen_silencio = 0.3 # Si hay menos de 0.3 segundos no cortamos

# Iterando sobre los segmentos para darle forma al output
for i in segmentos:
    inicio = i["start"]
    final = i["end"]
    texto = i ["text"]
    linea_formada = f"[{inicio:.2f}s - {final:.2f}s]: {texto}"
    print(linea_formada)
    # Array donde guardamos todos los valores
    todo.append(linea_formada)

    if not segmentos_agrupados:
        segmentos_agrupados.append({"start": inicio, "end": final})
    else:
        ultimo = segmentos_agrupados[-1]
        if inicio - ultimo["end"] <= margen_silencio:
            ultimo["end"] = final
        else:
            segmentos_agrupados.append({"start": inicio, "end": final})

# Abrimos un archivo, con permisos de escritura y guardamos solo el texto de la transcripcion
with open(archivo_salida, "w", encoding="utf-8") as archivo:
    archivo.write("\n".join(todo))

print("Transcripcion completa. Codificando")


archivo_instrucciones = "./output/instrucciones.txt"
video_final = "./output/neto.mp4"

# Formato que pide ffmpeg
with open(archivo_instrucciones, "w", encoding="utf-8") as f:
    f.write("ffconcat version 1.0\n")
    for i in segmentos_agrupados:
        f.write(f"file '../{origen}'\n")
        f.write(f"inpoint {i['start']:.2f}\n")
        f.write(f"outpoint {i['end']:.2f}\n")

print("[+] Instrucciones guardadas. Recortando el video.")

comando_ffmpeg = [
    "ffmpeg",
    "-y",                  # Sobrescribir el archivo de salida si ya existe
    "-f", "concat",        # Usar la función de concatenar
    "-safe", "0",          # Evitar errores de permisos con las rutas de los archivos
    "-i", archivo_instrucciones, # Le pasamos nuestro archivo .txt generado
    "-c:v", "libx264",          # Recodifica el video con precisión
    "-c:a", "aac",              # Recodifica el audio
    video_final            # Nombre del archivo resultante
]
proceso = subprocess.run(comando_ffmpeg, capture_output=True, text=True)

if proceso.returncode != 0:
    print("[!] Algo ha fallado" + proceso.stderr)
else:
    print(f"\n[+] ¡Proceso terminado! Video limpio guardado en: {video_final}")