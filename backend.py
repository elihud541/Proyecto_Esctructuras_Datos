import csv
import hashlib
import os
from datetime import datetime

#clase para guardar datos de cada archivo
class DatoArchivo:
	registros = []

	def __init__(self, direccion, peso, modificado):
		self.direccion = direccion
		self.peso = peso
		self.modificado = modificado
		self.h_parcial = ""
		self.h_final = ""
		DatoArchivo.registros.append(self)

	def ver_datos(self):
		return "Ruta: " + self.direccion + ", Tamaño: " + str(self.peso) + " bytes, Fecha: " + self.modificado

#funciones de calculo de hash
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

def hash_sha256(ruta_archivo):
	sha = hashlib.sha256()
	try:
		with open(ruta_archivo, "rb") as archivo:
			while True:
				trozo = archivo.read(65536)
				if not trozo:
					break
				sha.update(trozo)
		return sha.hexdigest()
	except Exception as e:
		MotorDuplicados.fallos.append("Error en hash completo de " + ruta_archivo + ": " + str(e))
		return None

#clase principal para recorrer carpetas y buscar duplicados
class MotorDuplicados:
	fallos = []
	mensaje = ""
	encontrados = {}

	def __init__(self):
		self.ignorar = ["$RECYCLE.BIN", "System Volume Information", "Windows", "ProgramData", "AppData"]
		self.rutas_vistas = []

	def es_omitido(self, nombre):
		if len(nombre) > 0:
			if nombre[0] == "." or nombre[0] == "~" or nombre[0] == "$":
				return True
		if nombre in self.ignorar:
			return True
		return False

	def recorrer(self, carpeta):
		try:
			elementos = os.listdir(carpeta)
		except Exception as e:
			MotorDuplicados.fallos.append("No se pudo abrir " + carpeta + ": " + str(e))
			return

		for nombre in elementos:
			if self.es_omitido(nombre):
				continue

			ruta = os.path.abspath(os.path.join(carpeta, nombre))

			if os.path.isdir(ruta):
				self.recorrer(ruta)
			elif os.path.isfile(ruta):
				extension = os.path.splitext(nombre)[1].lower()
				if extension == ".txt" or extension == ".jpg":
					if ruta not in self.rutas_vistas:
						try:
							tamano = os.path.getsize(ruta)
							tiempo = os.path.getmtime(ruta)
							fecha = datetime.fromtimestamp(tiempo).strftime("%Y-%m-%d %H:%M:%S")
							DatoArchivo(ruta, tamano, fecha)
							self.rutas_vistas.append(ruta)
							MotorDuplicados.mensaje = "Escaneando: " + nombre + " (" + str(len(DatoArchivo.registros)) + " encontrados)"
						except Exception as e:
							MotorDuplicados.fallos.append("Error en " + ruta + ": " + str(e))

	def iniciar_busqueda(self, lista_carpetas):
		DatoArchivo.registros.clear()
		MotorDuplicados.fallos.clear()
		self.rutas_vistas.clear()

		for carpeta in lista_carpetas:
			if os.path.isdir(carpeta):
				self.recorrer(carpeta)
			else:
				MotorDuplicados.fallos.append("La carpeta no existe: " + carpeta)

	#etapas de deteccion
	def agrupar_por_peso(self):
		grupos = {}
		for archivo in DatoArchivo.registros:
			if archivo.peso in grupos:
				grupos[archivo.peso].append(archivo)
			else:
				grupos[archivo.peso] = [archivo]

		candidatos = []
		for peso in grupos:
			if len(grupos[peso]) > 1:
				candidatos.append(grupos[peso])
		return candidatos

	def agrupar_por_hash_corto(self, lista_pesos):
		candidatos = []
		for bloque in lista_pesos:
			grupos = {}
			for archivo in bloque:
				corto = hash_rapido(archivo.direccion)
				if corto is not None:
					archivo.h_parcial = corto
					if corto in grupos:
						grupos[corto].append(archivo)
					else:
						grupos[corto] = [archivo]

			for clave, grupo in grupos.items():
				if len(grupo) > 1:
					candidatos.append(grupo)
		return candidatos

	def agrupar_por_hash_final(self, lista_cortos):
		MotorDuplicados.encontrados.clear()
		for bloque in lista_cortos:
			grupos = {}
			for archivo in bloque:
				completo = hash_sha256(archivo.direccion)
				if completo is not None:
					archivo.h_final = completo
					if completo in grupos:
						grupos[completo].append(archivo)
					else:
						grupos[completo] = [archivo]

			for clave, grupo in grupos.items():
				if len(grupo) > 1:
					MotorDuplicados.encontrados[clave] = grupo

	def ejecutar_analisis(self):
		MotorDuplicados.mensaje = "Etapa 1: Agrupando archivos por tamaño..."
		etapa1 = self.agrupar_por_peso()
		MotorDuplicados.mensaje = "Etapa 2: Calculando hash parcial (64 KB)..."
		etapa2 = self.agrupar_por_hash_corto(etapa1)
		MotorDuplicados.mensaje = "Etapa 3: Calculando hash completo SHA-256..."
		self.agrupar_por_hash_final(etapa2)
		MotorDuplicados.mensaje = "Escaneo terminado"
		return MotorDuplicados.encontrados

#funciones para calcular espacio y guardar csv
def texto_tamano(valor):
	if valor < 1024:
		return str(valor) + " B"
	elif valor < 1048576:
		return "%.2f KB" % (valor / 1024)
	else:
		return "%.2f MB" % (valor / 1048576)

def total_duplicado():
	total = 0
	for grupo in MotorDuplicados.encontrados.values():
		for archivo in grupo:
			total = total + archivo.peso
	return total

def espacio_libre():
	libre = 0
	for grupo in MotorDuplicados.encontrados.values():
		libre = libre + grupo[0].peso * (len(grupo) - 1)
	return libre

def crear_csv(archivo_destino):
	try:
		with open(archivo_destino, "w", newline="", encoding="utf-8") as destino:
			escritor = csv.writer(destino)
			escritor.writerow(["Grupo", "Ruta", "Tamano (bytes)", "Tamano", "Hash", "Espacio total del grupo (bytes)"])

			numero = 1
			for grupo in MotorDuplicados.encontrados.values():
				peso_grupo = grupo[0].peso * len(grupo)
				for archivo in grupo:
					escritor.writerow([numero, archivo.direccion, archivo.peso, texto_tamano(archivo.peso), archivo.h_final, peso_grupo])
				numero = numero + 1

			escritor.writerow([])
			escritor.writerow(["Espacio total ocupado por duplicados", texto_tamano(total_duplicado())])
			escritor.writerow(["Espacio potencialmente recuperable", texto_tamano(espacio_libre())])
		return True
	except Exception as e:
		MotorDuplicados.fallos.append("Error al exportar CSV: " + str(e))
		return False