

# Sistema de Detección de Archivos Duplicados por Contenido

> Aplicación de escritorio en **Python** con interfaz gráfica (**Tkinter**) que escanea carpetas de forma recursiva para detectar archivos `.txt` y `.jpg` idénticos en su contenido binario, utilizando una arquitectura de filtrado en 3 etapas (tamaño, hash parcial manual DJB2 y hash completo SHA-256).

**Materia:** Estructura de Datos y sus Aplicaciones
**Nrc:** 23592
**Periodo:** Otoño 2026  
**Integrantes:** Morales Ruiz Ali Emiliano y Mancera Lopez Daniel Elihud  

---

## Índice

1. [¿De qué trata el proyecto?](#1-de-qué-trata-el-proyecto)
2. [Estructura y ejecución](#2-estructura-y-ejecución)
3. [Lógica de deduplicación y caso de prueba](#3-lógica-de-deduplicación-y-caso-de-prueba)
4. [`backend.py` explicado por bloques](#4-backendpy-explicado-por-bloques)
5. [`frontend.py` explicado por bloques](#5-frontendpy-explicado-por-bloques)

---

## 1. ¿De qué trata el proyecto?

Al hacer respaldos o descargas repetidas, se acumulan copias exactas de los mismos archivos bajo distintos nombres (`Casa del conquistador.jpg` y `foto_copia.jpg`) en diferentes subcarpetas. Este programa detecta esos duplicados comparando **su contenido real** sin importar el nombre o ubicación.

El sistema separa el procesamiento de la ventana en dos archivos:
* **`backend.py`**: Recorre directorios, filtra extensiones, ejecuta las 3 etapas de hashing y exporta los resultados a CSV.
* **`frontend.py`**: Interfaz gráfica en `tkinter` que permite elegir carpetas, ver el progreso en tiempo real y consultar los grupos encontrados.

---

## 2. Estructura y ejecución

    Detector-Duplicados/
    │
    ├── backend.py        ← Motor de búsqueda, hashes (DJB2 y SHA-256) y exportación CSV
    ├── frontend.py       ← Interfaz gráfica (Tkinter) y ejecución en segundo plano
    └── README.md         ← Documentación del repositorio

### Requisitos y uso
No requiere instalar librerías externas; funciona únicamente con la biblioteca estándar de **Python 3.10+** (`os`, `csv`, `hashlib`, `datetime`, `threading`, `tkinter`).

1. Ejecuta `python frontend.py` desde la terminal (o abre directamente el archivo `.exe` compilado).
2. Presiona **Agregar Carpeta** para elegir las rutas a analizar.
3. Haz clic en **Iniciar Escaneo** y espera a que la barra de progreso termine.
4. Revisa los duplicados en la tabla, exporta el reporte con **Exportar CSV** o consulta fallos de lectura en **Ver Errores**.

---

## 3. Lógica de deduplicación y caso de prueba

Para no calcular un hash criptográfico pesado sobre todo el directorio, el sistema filtra los archivos en 3 etapas:

| Etapa | Método | Función |
| :--- | :--- | :--- |
| **1. Tamaño** | `os.path.getsize()` | Agrupa archivos con el mismo peso exacto en bytes y descarta los únicos. |
| **2. Hash Parcial** | **DJB2 manual (64 KB)** | Lee los primeros `65536` bytes de los candidatos para descartar archivos de igual tamaño con distinto contenido inicial. |
| **3. Hash Completo** | **SHA-256 por bloques** | Lee el archivo completo en trozos de `65536` bytes con `hashlib` para confirmar duplicados exactos sin saturar la RAM. |

**Ejemplo de prueba (`Prueba_Video`):**  
Al escanear una carpeta con dos subcarpetas anidadas (`subcarpeta_1` y `subcarpeta_2`) que contenían 7 archivos:
* Ignoró 1 archivo `.pdf` por extensión.
* Agrupó 2 imágenes `.jpg` (`1.90 MB`) y 4 textos `.txt` (`786 B`).
* En la Etapa 2 descartó el archivo trampa `Mismo Peso, Distinto Contenido.txt` (`786 B`) al diferir su huella DJB2.
* En la Etapa 3 confirmó 2 grupos duplicados (5 archivos), detectando **3.81 MB** ocupados y **1.91 MB** recuperables.

---

## 4. `backend.py` explicado por bloques

### 4.1 Modelo de datos (`DatoArchivo`)

    class DatoArchivo:
    	registros = []

    	def __init__(self, direccion, peso, modificado):
    		self.direccion = direccion
    		self.peso = peso
    		self.modificado = modificado
    		self.h_parcial = ""
    		self.h_final = ""
    		DatoArchivo.registros.append(self)

* Guarda la ruta absoluta, tamaño en bytes y fecha de modificación de cada `.txt` o `.jpg` válido.
* `registros` es una lista de clase que acumula automáticamente todos los archivos encontrados en el escaneo.

### 4.2 Cálculo de hashes (`hash_rapido` y `hash_sha256`)

    def hash_rapido(ruta_archivo):
    	valor = 5381
    	try:
    		with open(ruta_archivo, "rb") as archivo:
    			bloque = archivo.read(65536)
    			for byte in bloque:
    				valor = ((valor * 33) + byte) % 4294967296
    		return hex(valor)
    	except Exception as e:
    		MotorDuplicados.fallos.append("Error en hash parcial de " + ruta_archivo + ": " + str(e))
    		return None

* **`hash_rapido`:** Implementa el algoritmo **DJB2** leyendo en binario (`"rb"`) solo los primeros 64 KB (`65536` bytes) y aplicando aritmética modular de 32 bits (`4294967296`).
* **`hash_sha256`:** Lee el archivo completo en bloques de `65536` bytes mediante un ciclo `while` y actualiza `hashlib.sha256()`, permitiendo analizar archivos de hasta 100 MB sin llenar la memoria.
* Ambos bloques capturan excepciones (`try / except`) para registrar archivos bloqueados en `MotorDuplicados.fallos` sin cerrar el programa.

### 4.3 Recorrido recursivo y filtrado (`MotorDuplicados`)

* **`es_omitido(nombre)`:** Ignora carpetas del sistema (`$RECYCLE.BIN`, `Windows`, `System Volume Information`, `AppData`, `ProgramData`) y archivos ocultos/temporales (`.`, `~`, `$`).
* **`recorrer(carpeta)`:** Explora subcarpetas de forma recursiva con `os.listdir()`, filtra extensiones `.txt` y `.jpg` con `os.path.splitext()` y crea los objetos `DatoArchivo`.
* **`agrupar_por_peso`, `agrupar_por_hash_corto` y `agrupar_por_hash_final`:** Ejecutan secuencialmente las 3 etapas usando diccionarios para conservar únicamente los grupos con 2 o más coincidencias.

### 4.4 Cálculo de espacio y exportación CSV

* **`texto_tamano(valor)`:** Convierte bytes a `B`, `KB` o `MB`.
* **`total_duplicado()` y `espacio_libre()`:** Calculan el espacio total ocupado por los grupos repetidos y el espacio recuperable conservando una copia original por grupo (`peso * (cantidad - 1)`).
* **`crear_csv(archivo_destino)`:** Escribe la tabla de resultados y el resumen de espacio recuperable en formato `.csv`.

---

## 5. `frontend.py` explicado por bloques

### 5.1 Gestión de carpetas y botones

* Administra la lista `carpetas` y el componente `Listbox` mediante `agregar_carpeta()` y `quitar_carpeta()`, evitando rutas repetidas.
* `estado_botones()` bloquea los controles mientras corre un análisis para evitar ejecuciones simultáneas.

### 5.2 Ejecución en hilo secundario (`threading` y `vigilar_hilo`)

    	hilo = threading.Thread(target=ejecutar_motor, daemon=True)
    	hilo.start()
    	vigilar_hilo(hilo)

* **`iniciar_escaneo()`:** Lanza `ejecutar_motor` en un hilo separado (`daemon=True`) para que la ventana de Tkinter no se congele al procesar archivos grandes.
* **`vigilar_hilo(hilo)`:** Consulta cada 100 ms (`ventana.after(100, ...)`) si el hilo sigue activo para actualizar el texto de estado; al finalizar, detiene la barra de progreso y llena la tabla.

### 5.3 Tabla de resultados y ventanas auxiliares

* **`llenar_tabla()`:** Inserta los grupos duplicados en el widget `ttk.Treeview` y actualiza la etiqueta inferior con el conteo de archivos y espacio recuperable.
* **`exportar_csv()` y `ver_errores()`:** Permiten guardar el archivo `.csv` en disco y abrir una ventana secundaria (`Toplevel`) con el historial de errores capturados.


