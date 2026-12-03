from tkinter import *
from tkinter import ttk, filedialog, messagebox
import threading
import backend

#colores y lista de carpetas
color_fondo = "#001f3f"
color_boton = "#004080"
color_texto = "#ffffff"
carpetas = []

#funciones de la interfaz
def estado_botones(estado):
	boton_iniciar.config(state=estado)
	boton_csv.config(state=estado)
	boton_agregar.config(state=estado)
	boton_quitar.config(state=estado)

def agregar_carpeta():
	ruta = filedialog.askdirectory(title="Seleccionar carpeta para escanear")
	if ruta != "":
		if ruta not in carpetas:
			carpetas.append(ruta)
			lista_carpetas.insert(END, ruta)
		else:
			messagebox.showinfo("Aviso", "Esa carpeta ya fue agregada")

def quitar_carpeta():
	seleccion = lista_carpetas.curselection()
	if len(seleccion) > 0:
		indice = seleccion[0]
		lista_carpetas.delete(indice)
		del carpetas[indice]
	else:
		messagebox.showerror("Error", "Seleccione una carpeta de la lista para quitarla")

def ejecutar_motor():
	motor = backend.MotorDuplicados()
	motor.iniciar_busqueda(carpetas)
	motor.ejecutar_analisis()

def llenar_tabla():
	numero = 1
	for grupo in backend.MotorDuplicados.encontrados.values():
		peso_grupo = grupo[0].peso * len(grupo)
		for archivo in grupo:
			tabla.insert("", END, values=(
				"Grupo " + str(numero),
				archivo.direccion,
				backend.texto_tamano(archivo.peso),
				archivo.h_final,
				backend.texto_tamano(peso_grupo)
			))
		numero = numero + 1

	total_archivos = len(backend.DatoArchivo.registros)
	total_grupos = len(backend.MotorDuplicados.encontrados)
	espacio_total = backend.texto_tamano(backend.total_duplicado())
	espacio_recuperable = backend.texto_tamano(backend.espacio_libre())
	total_errores = len(backend.MotorDuplicados.fallos)

	texto_resumen = (
		"Archivos analizados: " + str(total_archivos)
		+ " | Grupos duplicados: " + str(total_grupos)
		+ " | Espacio total: " + espacio_total
		+ " | Espacio recuperable: " + espacio_recuperable
		+ " | Errores: " + str(total_errores)
	)
	etiqueta_resumen.config(text=texto_resumen)
	etiqueta_estado.config(text="Estado: Escaneo finalizado")

	if total_grupos == 0:
		messagebox.showinfo("Resultado", "No se encontraron archivos duplicados")

def vigilar_hilo(hilo):
	etiqueta_estado.config(text="Estado: " + backend.MotorDuplicados.mensaje)
	if hilo.is_alive():
		ventana.after(100, vigilar_hilo, hilo)
	else:
		barra_progreso.stop()
		estado_botones(NORMAL)
		llenar_tabla()

def iniciar_escaneo():
	if len(carpetas) == 0:
		messagebox.showerror("Error", "Agregue al menos una carpeta antes de escanear")
		return

	for fila in tabla.get_children():
		tabla.delete(fila)

	etiqueta_resumen.config(text="Escaneando archivos, espere...")
	etiqueta_estado.config(text="Estado: Iniciando...")
	estado_botones(DISABLED)
	barra_progreso.start(10)

	hilo = threading.Thread(target=ejecutar_motor, daemon=True)
	hilo.start()
	vigilar_hilo(hilo)

def exportar_csv():
	if len(backend.MotorDuplicados.encontrados) == 0:
		messagebox.showwarning("Aviso", "No hay duplicados para exportar")
		return

	destino = filedialog.asksaveasfilename(
		title="Guardar reporte CSV",
		defaultextension=".csv",
		filetypes=[("Archivos CSV", "*.csv")]
	)
	if destino != "":
		if backend.crear_csv(destino):
			messagebox.showinfo("Éxito", "Reporte CSV exportado correctamente")
		else:
			messagebox.showerror("Error", "No se pudo guardar el archivo CSV")

def ver_errores():
	ventana_errores = Toplevel(ventana)
	ventana_errores.title("Registro de Errores")
	ventana_errores.geometry("600x300")
	ventana_errores.grid_columnconfigure(0, weight=1)
	ventana_errores.grid_rowconfigure(0, weight=1)

	lista_errores = Listbox(ventana_errores)
	lista_errores.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)

	scroll_errores = ttk.Scrollbar(ventana_errores, orient=VERTICAL, command=lista_errores.yview)
	lista_errores.configure(yscrollcommand=scroll_errores.set)
	scroll_errores.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=10)

	if len(backend.MotorDuplicados.fallos) == 0:
		lista_errores.insert(END, "No se registraron errores durante el escaneo.")
	else:
		for fallo in backend.MotorDuplicados.fallos:
			lista_errores.insert(END, fallo)

#instancia de la clase Tk
ventana = Tk()
ventana.title("Detector de Archivos Duplicados AyD")
ventana.geometry("950x620")
ventana.config(bg=color_fondo)
ventana.grid_columnconfigure(0, weight=1)
ventana.grid_rowconfigure(4, weight=1)

#titulo
etiqueta_titulo = Label(ventana, text="Sistema de Detección de Archivos Duplicados (Ali -- Daniel)", bg=color_fondo, fg=color_texto, font=("Arial", 16, "bold"))
etiqueta_titulo.grid(row=0, column=0, pady=10)

#carpetas
marco_carpetas = Frame(ventana, bg=color_fondo)
marco_carpetas.grid(row=1, column=0, sticky="ew", padx=15, pady=5)
marco_carpetas.grid_columnconfigure(0, weight=1)

etiqueta_carpetas = Label(marco_carpetas, text="Carpetas seleccionadas (.txt y .jpg):", fg=color_texto, bg=color_fondo, font=("Arial", 10, "bold"))
etiqueta_carpetas.grid(row=0, column=0, sticky="w", pady=(0, 5))

lista_carpetas = Listbox(marco_carpetas, height=4)
lista_carpetas.grid(row=1, column=0, sticky="ew")

scroll_carpetas = ttk.Scrollbar(marco_carpetas, orient=VERTICAL, command=lista_carpetas.yview)
lista_carpetas.configure(yscrollcommand=scroll_carpetas.set)
scroll_carpetas.grid(row=1, column=1, sticky="ns")

#botones
marco_botones = Frame(ventana, bg=color_fondo)
marco_botones.grid(row=2, column=0, sticky="ew", padx=15, pady=5)
marco_botones.grid_columnconfigure(4, weight=1)

boton_agregar = Button(marco_botones, text="Agregar Carpeta", command=agregar_carpeta, fg=color_texto, bg=color_boton, font=("Arial", 10, "bold"))
boton_agregar.grid(row=0, column=0, padx=5)

boton_quitar = Button(marco_botones, text="Quitar Carpeta", command=quitar_carpeta, fg=color_texto, bg=color_boton, font=("Arial", 10, "bold"))
boton_quitar.grid(row=0, column=1, padx=5)

boton_iniciar = Button(marco_botones, text="Iniciar Escaneo", command=iniciar_escaneo, fg=color_texto, bg=color_boton, font=("Arial", 10, "bold"))
boton_iniciar.grid(row=0, column=2, padx=5)

boton_csv = Button(marco_botones, text="Exportar CSV", command=exportar_csv, fg=color_texto, bg=color_boton, font=("Arial", 10, "bold"))
boton_csv.grid(row=0, column=3, padx=5)

boton_errores = Button(marco_botones, text="Ver Errores", command=ver_errores, fg=color_texto, bg=color_boton, font=("Arial", 10, "bold"))
boton_errores.grid(row=0, column=5, padx=5, sticky="e")

#progreso
marco_progreso = Frame(ventana, bg=color_fondo)
marco_progreso.grid(row=3, column=0, sticky="ew", padx=15, pady=5)
marco_progreso.grid_columnconfigure(0, weight=1)

etiqueta_estado = Label(marco_progreso, text="Estado: Listo para escanear", fg=color_texto, bg=color_fondo, font=("Arial", 10))
etiqueta_estado.grid(row=0, column=0, sticky="w")

barra_progreso = ttk.Progressbar(marco_progreso, mode="indeterminate")
barra_progreso.grid(row=1, column=0, sticky="ew", pady=3)

#tabla de resultados
marco_tabla = Frame(ventana)
marco_tabla.grid(row=4, column=0, sticky="nsew", padx=15, pady=5)
marco_tabla.grid_columnconfigure(0, weight=1)
marco_tabla.grid_rowconfigure(0, weight=1)

columnas = ("c1", "c2", "c3", "c4", "c5")
titulos = ["Grupo", "Ruta", "Tamaño", "Hash SHA-256", "Espacio Total del Grupo"]
anchos = [70, 360, 90, 230, 140]

tabla = ttk.Treeview(marco_tabla, columns=columnas, show="headings")
for i in range(5):
	tabla.heading(columnas[i], text=titulos[i])
	tabla.column(columnas[i], width=anchos[i])
tabla.grid(row=0, column=0, sticky="nsew")

scroll_vertical = ttk.Scrollbar(marco_tabla, orient=VERTICAL, command=tabla.yview)
scroll_horizontal = ttk.Scrollbar(marco_tabla, orient=HORIZONTAL, command=tabla.xview)
tabla.configure(yscrollcommand=scroll_vertical.set, xscrollcommand=scroll_horizontal.set)
scroll_vertical.grid(row=0, column=1, sticky="ns")
scroll_horizontal.grid(row=1, column=0, sticky="ew")

#resumen
etiqueta_resumen = Label(ventana, text="Archivos analizados: 0 | Grupos duplicados: 0 | Espacio total: 0 B | Espacio recuperable: 0 B", fg=color_texto, bg=color_fondo, font=("Arial", 10, "bold"))
etiqueta_resumen.grid(row=5, column=0, pady=10)

#ejecucion de ventana
ventana.mainloop()