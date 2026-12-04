

# Sistema de Detección de Archivos Duplicados por Contenido

> Aplicación de escritorio en **Python** con interfaz gráfica (**Tkinter**) que escanea carpetas de forma recursiva para detectar archivos `.txt` y `.jpg` idénticos en su contenido binario, utilizando una arquitectura de filtrado en 3 etapas (tamaño, hash parcial manual DJB2 y hash completo SHA-256).

**Materia:** Estructura de Datos y sus Aplicaciones
**Nrc:** 23592
**Periodo:** Otoño 2026  
**Integrantes:** Morales Ruiz Ali Emiliano y Mancera Lopez Daniel Elihud  

---

## Índice

1. [¿De qué trata el proyecto?](#1-de-qué-trata-el-proyecto)
2. [Estructura del proyecto](#2-estructura-del-proyecto)
3. [Requisitos y cómo ejecutar el programa](#3-requisitos-y-cómo-ejecutar-el-programa)
4. [Arquitectura de 3 etapas (Lógica de Deduplicación)](#4-arquitectura-de-3-etapas-lógica-de-deduplicación)
5. [Ejemplo práctico de funcionamiento](#5-ejemplo-práctico-de-funcionamiento)
6. [`backend.py` explicado por bloques](#6-backendpy-explicado-por-bloques)
7. [`frontend.py` explicado por bloques](#7-frontendpy-explicado-por-bloques)

---

## 1. ¿De qué trata el proyecto?

Al hacer respaldos o descargar archivos repetidamente, es común terminar con copias exactas del mismo documento o imagen guardadas bajo distintos nombres (`Casa del conquistador.jpg` y `foto_copia.jpg`) en diferentes subcarpetas. Este programa detecta esos duplicados analizando **el contenido binario real de los archivos** y no su nombre o fecha.

Para que el análisis sea rápido y no sature la memoria RAM ni congele la ventana al revisar archivos grandes (de hasta 100 MB), el sistema está dividido en dos módulos independientes:
* **`backend.py`**: El motor lógico que recorre directorios, filtra extensiones, calcula los hashes y genera el reporte CSV.
* **`frontend.py`**: La interfaz gráfica construida con `tkinter` que permite agregar carpetas, mostrar el progreso en tiempo real y consultar los grupos encontrados.

---

## 2. Estructura del proyecto

    Detector-Duplicados/
    │
    ├── backend.py        ← Motor de búsqueda, algoritmos hash (DJB2 y SHA-256) y exportación CSV
    ├── frontend.py       ← Interfaz gráfica de usuario (Tkinter) y manejo de hilos (threading)
    └── README.md         ← Documentación técnica del repositorio

*(Si descargas el ejecutable `.exe` compilado, puedes abrir directamente la aplicación en Windows sin necesidad de tener Python instalado).*

---

## 3. Requisitos y cómo ejecutar el programa

### Dependencias
El proyecto utiliza **únicamente la biblioteca estándar de Python** (no hace falta instalar librerías externas con `pip`):
* **Python 3.10 o superior**
* Módulos integrados utilizados: `os`, `csv`, `hashlib`, `datetime`, `threading`, `tkinter`.

### Ejecución desde código fuente
1. Abre una terminal dentro de la carpeta del proyecto donde están `frontend.py` y `backend.py`.
2. Ejecuta el archivo principal de la interfaz gráfica:

    python frontend.py

*(En Linux o macOS puede ser necesario usar `python3 frontend.py`)*.

### Instrucciones de uso
1. Haz clic en **Agregar Carpeta** y selecciona una o varias carpetas para analizar.
2. Presiona **Iniciar Escaneo**. La barra de estado mostrará qué etapa se está ejecutando en tiempo real.
3. Consulta los archivos repetidos agrupados en la tabla central y el cálculo de **Espacio recuperable** en la parte inferior.
4. Opcionalmente, presiona **Exportar CSV** para guardar el reporte en disco o **Ver Errores** para revisar si alguna carpeta o archivo no pudo leerse.

---

## 4. Arquitectura de 3 etapas (Lógica de Deduplicación)

Para evitar calcular un hash criptográfico completo sobre cada archivo encontrado, el sistema aplica un embudo de 3 filtros sucesivos:

| Etapa | Método utilizado | ¿Qué hace? |
| :--- | :--- | :--- |
| **Etapa 1** | Comparación de `os.path.getsize()` | Agrupa archivos con exactamente el mismo peso en bytes. Los archivos de tamaño único se descartan al instante sin abrirse. |
| **Etapa 2** | **Hash Parcial Manual (DJB2)** | Lee únicamente los primeros **64 KB** (`65536` bytes) de los candidatos de la Etapa 1. Descarta archivos que pesan lo mismo pero tienen distinto inicio. |
| **Etapa 3** | **Hash Completo (SHA-256)** | Lee el archivo completo en bloques de **64 KB** con `hashlib.sha256()`. Confirma al 100% que dos o más archivos son idénticos byte por byte. |

---

## 5. Ejemplo práctico de funcionamiento

Al escanear un directorio con carpetas anidadas (`Prueba_Video`, `subcarpeta_1` y `subcarpeta_2`) que contiene imágenes `.jpg`, textos `.txt`, un archivo `.pdf` y un archivo trampa (`Mismo Peso, Distinto Contenido.txt` de `786 B`, igual en tamaño a `Notas_de_Texto.txt`):

1. **Filtrado de extensión:** Ignora el `.pdf` y registra los 6 archivos `.txt` y `.jpg` válidos.
2. **Etapa 1 (Tamaño):** Forma dos grupos candidatos (2 imágenes de `1.90 MB` y 4 textos de `786 B`).
3. **Etapa 2 (DJB2):** Descarta `Mismo Peso, Distinto Contenido.txt` porque su huella en los primeros 64 KB no coincide con los demás textos de `786 B`.
4. **Etapa 3 (SHA-256):** Confirma 2 grupos duplicados (5 archivos en total), reportando **3.81 MB** de espacio ocupado y **1.91 MB** de espacio potencialmente recuperable.

---

## 6. `backend.py` explicado por bloques

Este archivo contiene toda la lógica de datos y algoritmos de deduplicación. No incluye código de interfaz gráfica.

### 6.1 Importaciones y modelo de datos (`DatoArchivo`)

    import csv
    import hashlib
    import os
    from datetime import datetime

    class DatoArchivo:
    	registros = []

    	def __init__(self, direccion, peso, modificado):
    		self.direccion = direccion
    		self.peso = peso
    		self.modificado = modificado
    		self.h_parcial = ""
    		self.h_final = ""
    		DatoArchivo.registros.append(self)

* **Bibliotecas:** `os` obtiene rutas, tamaños y fechas; `hashlib` calcula el SHA-256; `csv` genera el archivo exportable; `datetime` formatea la fecha de modificación.
* **Clase `DatoArchivo`:** Representa cada archivo `.txt` o `.jpg` detectado. Almacena su ruta absoluta (`direccion`), peso en bytes (`peso`), fecha (`modificado`) y sus hashes parcial y final.
* **`registros = []`:** Lista de clase que guarda automáticamente cada instancia creada para llevar el inventario global del escaneo.

### 6.2 Funciones de cálculo de Hash (`hash_rapido` y `hash_sha256`)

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

* **`hash_rapido` (Algoritmo DJB2 manual):** Abre el archivo en lectura binaria (`"rb"`), lee solo los primeros `65536` bytes (64 KB) e inicia el acumulador en `5381`. Por cada byte leído multiplica por `33`, suma el byte y aplica módulo $2^{32}$ (`4294967296`) antes de devolver el resultado en hexadecimal.
* **`hash_sha256`:** Abre el archivo en modo binario y utiliza un ciclo `while True` leyendo trozos de `65536` bytes (`archivo.read(65536)`) para actualizar `sha.update(trozo)`. Leer por bloques permite procesar archivos de hasta 100 MB sin cargar todo el archivo en la RAM.
* **Control de errores (`try / except`):** Si un archivo está bloqueado o dañado, guarda el mensaje en `MotorDuplicados.fallos` y devuelve `None` sin detener el programa.

### 6.3 Recorrido recursivo y exclusión de sistema (`MotorDuplicados`)

    	def es_omitido(self, nombre):
    		if len(nombre) > 0:
    			if nombre[0] == "." or nombre[0] == "~" or nombre[0] == "$":
    				return True
    		if nombre in self.ignorar:
    			return True
    		return False

* **`es_omitido`:** Filtra carpetas del sistema operativo (`$RECYCLE.BIN`, `Windows`, `System Volume Information`, `AppData`, `ProgramData`) y archivos ocultos o temporales que inician con `.`, `~` o `$`.
* **`recorrer(carpeta)`:** Explora el directorio actual con `os.listdir()`. Si encuentra una subcarpeta válida, se llama recursivamente (`self.recorrer(ruta)`). Si encuentra un archivo, revisa con `os.path.splitext()` que su extensión sea `.txt` o `.jpg` antes de guardarlo en `DatoArchivo`.

### 6.4 Las 3 etapas de filtrado (`agrupar_por_*`)

* **`agrupar_por_peso()` (Etapa 1):** Agrupa los registros en un diccionario usando `archivo.peso` como clave y devuelve solo las listas con más de 1 archivo (`len > 1`).
* **`agrupar_por_hash_corto(lista_pesos)` (Etapa 2):** Calcula `hash_rapido()` sobre los grupos empatados en tamaño y reagrupa por hash DJB2, conservando únicamente los grupos con 2 o más coincidencias.
* **`agrupar_por_hash_final(lista_cortos)` (Etapa 3):** Calcula `hash_sha256()` sobre los candidatos finales y guarda los duplicados confirmados en `MotorDuplicados.encontrados`.

### 6.5 Cálculo de espacio y exportación CSV

* **`texto_tamano(valor)`:** Formatea valores en bytes a `B`, `KB` o `MB`.
* **`total_duplicado()`:** Suma el espacio total ocupado por todos los archivos dentro de los grupos duplicados.
* **`espacio_libre()`:** Calcula el espacio que puede liberarse conservando una copia original por cada grupo (`peso * (cantidad - 1)`).
* **`crear_csv(archivo_destino)`:** Exporta fila por fila cada duplicado encontrado (grupo, ruta, tamaño en bytes, tamaño legible, hash SHA-256 y espacio total del grupo) junto con el resumen final de espacio recuperable.

---

## 7. `frontend.py` explicado por bloques

Este archivo construye la ventana gráfica y conecta las acciones del usuario con `backend.py`.

### 7.1 Configuración visual y gestión de carpetas

    color_fondo = "#001f3f"
    color_boton = "#004080"
    color_texto = "#ffffff"
    carpetas = []

* Define la paleta de colores de la ventana y la lista `carpetas` donde se almacenan las rutas agregadas mediante `filedialog.askdirectory()`.
* **`agregar_carpeta()` y `quitar_carpeta()`:** Administran el `Listbox` superior y evitan agregar rutas duplicadas.

### 7.2 Ejecución en segundo plano (`threading` y `vigilar_hilo`)

    def iniciar_escaneo():
    	...
    	estado_botones(DISABLED)
    	barra_progreso.start(10)

    	hilo = threading.Thread(target=ejecutar_motor, daemon=True)
    	hilo.start()
    	vigilar_hilo(hilo)

* **Uso de hilos (`threading`):** Al lanzar `ejecutar_motor` en un hilo secundario (`daemon=True`), la interfaz gráfica sigue respondiendo mientras se leen archivos pesados en disco.
* **`vigilar_hilo(hilo)`:** Revisa cada 100 ms (`ventana.after(100, ...)`) el estado del hilo. Mientras trabaja, actualiza `etiqueta_estado` con el progreso actual; al terminar, detiene la barra de progreso, habilita los botones y llama a `llenar_tabla()`.

### 7.3 Tabla de resultados (`ttk.Treeview`) y ventanas auxiliares

* **`llenar_tabla()`:** Rellena el componente `Treeview` mostrando cada archivo bajo su etiqueta de grupo (`Grupo 1`, `Grupo 2`, etc.), su ruta, tamaño, hash SHA-256 y peso acumulado del grupo, actualizando también el resumen inferior.
* **`exportar_csv()`:** Abre el cuadro de guardado (`filedialog.asksaveasfilename`) y ejecuta `backend.crear_csv()`.
* **`ver_errores()`:** Abre una ventana emergente (`Toplevel`) con el listado de errores registrados en `MotorDuplicados.fallos` durante el recorrido.


