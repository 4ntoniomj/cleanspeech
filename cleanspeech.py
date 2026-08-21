import whisper
import sys
import os
import subprocess
import shutil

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
resultado = modelo.transcribe(origen, language=idioma, fp16=False, word_timestamps=True)
segmentos = resultado["segments"]

# Declaramos i que lo usaremos para comprobar si es la primera iteración
todo = []

segmentos_agrupados = []
margen_silencio = 0.4 # Si hay menos de 0.4 segundos no cortamos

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
print("Transcripcion completa. Preparando cortes exactos...")
# Creamos una carpeta temporal para los clips
os.makedirs("./output/temp", exist_ok=True)
archivo_instrucciones = "./output/instrucciones.txt"
video_final = "./output/neto.mp4"

# 1. GENERAR LOS TROZOS EXACTOS (Renderizado preciso)
with open(archivo_instrucciones, "w", encoding="utf-8") as f:
    f.write("ffconcat version 1.0\n")
    
    for indice, i in enumerate(segmentos_agrupados):
        inicio = i["start"]
        duracion = i["end"] - i["start"]
        archivo_trozo = f"./output/temp/trozo_{indice}.mp4"
        
        print(f"[*] Cortando bloque {indice + 1}/{len(segmentos_agrupados)}...")
        
        comando_corte = [
            "ffmpeg",
            "-y",
            "-ss", str(inicio),   # Busca el minuto exacto rápidamente
            "-i", origen,         # Lee el video
            "-t", str(duracion),  # Graba solo la duración de este fragmento
            "-c:v", "libx264",    # Fuerza el recodificado para precisión milimétrica
            "-c:a", "aac",
            archivo_trozo
        ]
        
        # Ejecuta el corte en silencio para no saturar tu pantalla
        subprocess.run(comando_corte, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # Apunta este clip en la lista final
        f.write(f"file 'temp/trozo_{indice}.mp4'\n")

print("[+] Todos los trozos generados. Uniendo el video final...")

# 2. PEGAR LOS TROZOS (Instantáneo y sin errores)
comando_unir = [
    "ffmpeg",
    "-y",
    "-f", "concat",
    "-safe", "0",
    "-i", archivo_instrucciones,
    "-c", "copy",  # Ahora sí usamos 'copy' porque los trozos ya están renderizados
    video_final
]

proceso = subprocess.run(comando_unir, capture_output=True, text=True)

if proceso.returncode != 0:
    print("[!] Algo ha fallado al unir:\n" + proceso.stderr)
else:
    print(f"\n[+] ¡Proceso terminado! Video limpio guardado en: {video_final}")
    
    # 3. LIMPIEZA DE LA BASURA TEMPORAL
    print("[*] Limpiando archivos temporales...")
    try:
        shutil.rmtree("./output/temp")
        os.remove(archivo_instrucciones)
        print("[+] Limpieza completada. ¡Carpeta limpia!")
    except Exception as e:
        print(f"[!] Aviso: No se pudo borrar la basura temporal automáticamente: {e}")