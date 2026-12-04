<img width="437" height="359" alt="image" src="https://github.com/user-attachments/assets/4b6314b2-bb27-4749-a639-556ef459e5e7" /># Proyecto_Esctructuras_Datos

# Sistema de Detección de Archivos Duplicados por Contenido

> Aplicación de escritorio en **Python** con interfaz gráfica (**Tkinter**) que escanea carpetas de forma recursiva para detectar archivos `.txt` y `.jpg` idénticos en su contenido binario, utilizando una arquitectura de filtrado en 3 etapas (tamaño, hash parcial manual DJB2 y hash completo SHA-256).

**Materia:** Estructura de Datos y sus Aplicaciones
**Nrc:** 23592
**Periodo:** Otoño 2026  
**Integrantes:** Morales Ruiz Ali Emiliano y Mancera Lopez Daniel Elihud  

## Índice

1. [¿De qué trata el proyecto?](#1-de-qué-trata-el-proyecto)
2. [Estructura del proyecto](#2-estructura-del-proyecto)
3. [Requisitos y cómo ejecutar el programa](#3-requisitos-y-cómo-ejecutar-el-programa)
4. [Arquitectura de 3 etapas (Lógica de Deduplicación)](#4-arquitectura-de-3-etapas-lógica-de-deduplicación)
5. [Ejemplo práctico de funcionamiento](#5-ejemplo-práctico-de-funcionamiento)
6. [`backend.py` explicado](#6-backendpy-explicado-por-bloques)
7. [`frontend.py` explicado](#7-frontendpy-explicado-por-bloques)

---

## 1. ¿De qué trata el proyecto?

Al hacer respaldos o descargar archivos repetidamente, es común terminar con copias exactas del mismo documento o imagen guardadas bajo distintos nombres (`Casa del conquistador.jpg` y `foto_copia.jpg`) en diferentes subcarpetas. Este programa detecta esos duplicados analizando **el contenido binario real de los archivos** y no su nombre o fecha.

Para que el análisis sea rápido y no sature la memoria RAM ni congele la ventana al revisar archivos grandes (de hasta 100 MB), el sistema está dividido en dos módulos independientes:
* **`backend.py`**: El motor lógico que recorre directorios, filtra extensiones, calcula los hashes y genera el reporte CSV.
* **`frontend.py`**: La interfaz gráfica construida con `tkinter` que permite agregar carpetas, mostrar el progreso en tiempo real y consultar los grupos encontrados.

---

## 2. Estructura del proyecto

```text
Detector-Duplicados/
│
├── backend.py        ← Motor de búsqueda, algoritmos hash (DJB2 y SHA-256) y exportación CSV
├── frontend.py       ← Interfaz gráfica de usuario (Tkinter) y manejo de hilos (threading)
└── README.md         ← Documentación técnica del repositorio

```
### Requisitos y uso
No requiere instalar librerías externas; funciona únicamente con la biblioteca estándar de **Python 3.10+** (`os`, `csv`, `hashlib`, `datetime`, `threading`, `tkinter`).

1. Ejecuta `python frontend.py` desde la terminal (o abre directamente el archivo `.exe` compilado).
2. Presiona **Agregar Carpeta** para elegir las rutas a analizar.
3. Haz clic en **Iniciar Escaneo** y espera a que la barra de progreso termine.
4. Revisa los duplicados en la tabla, exporta el reporte con **Exportar CSV** o consulta fallos de lectura en **Ver Errores**.

---
```
## 3. Lógica de deduplicación y caso de prueba

Para no calcular un hash criptográfico pesado sobre todo el directorio, el sistema filtra los archivos en 3 etapas:

| Etapa | Método | Función |
| --- | --- | --- |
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


