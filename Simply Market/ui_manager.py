"""Gestor de interfaces para Simply Market."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict, List, Optional, Sequence

import print_service

FACTURACION_OPTIONS = (
	"Factura A",
	"Factura B",
	"Factura C",
)

IVA_OPTIONS = (
	"Consumidor Final",
	"Responsable Inscripto",
	"Monotributista",
	"Exento",
	"Responsable No Inscripto",
	"Exportacion",
)

GENERIC_CLIENT_NAME = "Particular"

IVA_CONDITION_TO_RATE = {
	"Consumidor Final": 0.21,
	"Responsable Inscripto": 0.21,
	"Monotributista": 0.0,
	"Exento": 0.0,
	"Responsable No Inscripto": 0.21,
	"Exportacion": 0.0,
}

PURCHASE_IVA_CHOICES = {
	"21% - Tasa general": 0.21,
	"10.5% - Bienes seleccionados": 0.105,
	"27% - Servicios especiales": 0.27,
	"0% - Exento": 0.0,
}

USER_ROLES = ("admin", "vendedor")

FACTURA_ALLOWED_CONDITIONS = {
	"Factura A": {"Responsable Inscripto", "Monotributista"},
	"Factura B": {"Consumidor Final", "Exento"},
	"Factura C": None,
}


def facturas_permitidas(condicion_iva: str) -> List[str]:
	permitidas: List[str] = []
	for factura, condiciones in FACTURA_ALLOWED_CONDITIONS.items():
		if condiciones is None or condicion_iva in condiciones:
			permitidas.append(factura)
	if not permitidas:
		return ["Factura C"]
	return permitidas


def factura_es_valida(factura: str, condicion_iva: str) -> bool:
	condiciones = FACTURA_ALLOWED_CONDITIONS.get(factura)
	if condiciones is None:
		return True
	return condicion_iva in condiciones


class LoginWindow(ttk.Frame):
	"""Ventana de inicio de sesion."""

	def __init__(
		self,
		master: tk.Misc,
		*,
		on_login: Optional[Callable[[str, str], None]] = None,
		on_exit: Optional[Callable[[], None]] = None,
	) -> None:
		super().__init__(master, padding=32)
		self.on_login = on_login
		self.on_exit = on_exit
		self.brand_name = "Simply Market"
		self._build_layout()

	def _build_layout(self) -> None:
		self.columnconfigure(0, weight=1)

		header = ttk.Label(
			self,
			text=self.brand_name,
			font=("Segoe UI", 20, "bold"),
			style="Base.TLabel",
			justify="center",
		)
		header.grid(row=0, column=0, sticky="ew")

		tagline = ttk.Label(
			self,
			text="Sistema integral de ventas para el Instituto Nuevo Cuyo",
			font=("Segoe UI", 10),
			justify="center",
			wraplength=360,
		)
		tagline.grid(row=1, column=0, pady=(4, 24), sticky="ew")

		form_card = ttk.LabelFrame(self, text="Ingresa a tu cuenta")
		form_card.grid(row=2, column=0, sticky="nsew")
		form_card.columnconfigure(0, weight=1)

		self.username_var = tk.StringVar()
		self.password_var = tk.StringVar()

		lbl_user = ttk.Label(form_card, text="Usuario", style="Base.TLabel")
		lbl_user.grid(row=0, column=0, sticky="w", pady=(8, 2), padx=12)
		self.entry_user = ttk.Entry(form_card, textvariable=self.username_var)
		self.entry_user.grid(row=1, column=0, sticky="ew", padx=12)

		lbl_pass = ttk.Label(form_card, text="Contraseña", style="Base.TLabel")
		lbl_pass.grid(row=2, column=0, sticky="w", pady=(12, 2), padx=12)
		self.entry_pass = ttk.Entry(
			form_card,
			textvariable=self.password_var,
			show="*",
		)
		self.entry_pass.grid(row=3, column=0, sticky="ew", padx=12)

		self.entry_user.focus_set()

		btn_frame = ttk.Frame(form_card)
		btn_frame.grid(row=4, column=0, pady=16, padx=12, sticky="ew")
		btn_frame.columnconfigure(0, weight=1)

		self.login_button = ttk.Button(
			btn_frame,
			text="Ingresar",
			command=self._emit_login,
		)
		self.login_button.grid(row=0, column=0, sticky="ew")

		self.entry_pass.bind("<Return>", lambda _: self._emit_login())
		self.entry_user.bind("<Return>", lambda _: self._emit_login())

		footer = ttk.Frame(self, padding=(0, 24, 0, 0))
		footer.grid(row=3, column=0, sticky="ew")
		footer.columnconfigure(0, weight=1)
		self.exit_button = ttk.Button(
			footer,
			text="Salir",
			command=self._emit_exit,
		)
		self.exit_button.grid(row=0, column=0, sticky="e")

	def _emit_login(self) -> None:
		username = self.username_var.get().strip()
		password = self.password_var.get()
		if not username or not password:
			messagebox.showwarning("Datos incompletos", "Completa usuario y contraseña.", parent=self)
			return
		if self.on_login:
			self.on_login(username, password)

	def _emit_exit(self) -> None:
		if self.on_exit:
			self.on_exit()
			return
		self.winfo_toplevel().destroy()


class MainWindow(ttk.Frame):
	"""Contenedor principal luego del login."""

	def __init__(self, master: tk.Misc, *, db_module: Any, user: Dict[str, Any]) -> None:
		super().__init__(master, padding=16)
		self.db = db_module
		self.user = user
		self._build_layout()

	def _build_layout(self) -> None:
		self.pack(fill="both", expand=True)
		header = ttk.Frame(self)
		header.pack(fill="x", pady=(0, 8))
		title = ttk.Label(
			header,
			text="Panel principal - Simply Market",
			font=("Segoe UI", 16, "bold"),
		)
		title.pack(side="left")

		user_info = ttk.Label(header, text=f"Usuario: {self.user['username']} ({self.user['rol']})")
		user_info.pack(side="right")

		self.notebook = ttk.Notebook(self, style="Brand.TNotebook")
		self.notebook.pack(fill="both", expand=True)

		self.products_tab = ProductsTab(
			self.notebook,
			db=self.db,
			on_products_changed=self._on_products_changed,
		)
		self.notebook.add(self.products_tab, text="Productos")

		self.sales_tab = SalesTab(
			self.notebook,
			db=self.db,
			user=self.user,
		)
		self.notebook.add(self.sales_tab, text="Ventas")

		self.clients_tab = ContactsTab(
			self.notebook,
			db=self.db,
			entity_name="Cliente",
			list_fn=self.db.list_clients,
			create_fn=self.db.create_client,
			update_fn=self.db.update_client,
			delete_fn=self.db.delete_client,
			on_data_changed=self._on_clients_changed,
		)
		self.notebook.add(self.clients_tab, text="Clientes")

		self.providers_tab = ContactsTab(
			self.notebook,
			db=self.db,
			entity_name="Proveedor",
			list_fn=self.db.list_providers,
			create_fn=self.db.create_provider,
			update_fn=self.db.update_provider,
			delete_fn=self.db.delete_provider,
			on_data_changed=self._on_providers_changed,
		)
		self.notebook.add(self.providers_tab, text="Proveedores")

		self.purchases_tab = PurchasesTab(
			self.notebook,
			db=self.db,
			on_products_changed=self._on_products_changed,
		)
		self.notebook.add(self.purchases_tab, text="Compras")

		if self.user["rol"].lower() == "admin":
			self.users_tab = UsersTab(
				self.notebook,
				db=self.db,
				current_user_id=self.user["id"],
			)
			self.notebook.add(self.users_tab, text="Usuarios")

		self._on_products_changed()
		self._on_clients_changed()
		self._on_providers_changed()
		self.purchases_tab.refresh_history()

	def _on_products_changed(self) -> None:
		self.products_tab.refresh_list()
		self.sales_tab.refresh_products()
		self.purchases_tab.refresh_products()

	def _on_clients_changed(self) -> None:
		self.clients_tab.refresh_list()
		self.sales_tab.refresh_clients()

	def _on_providers_changed(self) -> None:
		self.providers_tab.refresh_list()
		self.purchases_tab.refresh_providers()


class ProductsTab(ttk.Frame):
	"""CRUD de productos."""

	def __init__(
		self,
		master: tk.Misc,
		*,
		db: Any,
		on_products_changed: Optional[Callable[[], None]] = None,
	) -> None:
		super().__init__(master, padding=12)
		self.db = db
		self.on_products_changed = on_products_changed
		self.product_id: Optional[int] = None
		self._build_layout()

	def _build_layout(self) -> None:
		self.columnconfigure(0, weight=3)
		self.columnconfigure(1, weight=2)

		table_frame = ttk.Frame(self)
		table_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
		table_frame.columnconfigure(0, weight=1)
		table_frame.rowconfigure(0, weight=1)

		columns = ("nombre", "descripcion", "precio_compra", "precio_venta", "stock")
		self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
		self.tree.heading("nombre", text="Nombre")
		self.tree.heading("descripcion", text="Descripcion")
		self.tree.heading("precio_compra", text="P. Compra")
		self.tree.heading("precio_venta", text="P. Venta")
		self.tree.heading("stock", text="Stock")
		self.tree.column("descripcion", width=160)
		self.tree.column("precio_compra", width=80, anchor="e")
		self.tree.column("precio_venta", width=80, anchor="e")
		self.tree.column("stock", width=60, anchor="center")
		self.tree.grid(row=0, column=0, sticky="nsew")

		scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
		self.tree.configure(yscrollcommand=scroll.set)
		scroll.grid(row=0, column=1, sticky="ns")
		self.tree.bind("<<TreeviewSelect>>", lambda _: self._load_selected())

		form = ttk.LabelFrame(self, text="Datos del producto", padding=12)
		form.grid(row=0, column=1, sticky="nsew")
		for i in range(0, 6):
			form.rowconfigure(i, weight=0)
		form.columnconfigure(1, weight=1)

		self.nombre_var = tk.StringVar()
		self.descripcion_var = tk.StringVar()
		self.precio_compra_var = tk.StringVar()
		self.precio_venta_var = tk.StringVar()
		self.stock_var = tk.StringVar()

		_build_labeled_entry(form, "Nombre", self.nombre_var, row=0)
		_build_labeled_entry(form, "Descripcion", self.descripcion_var, row=1)
		_build_labeled_entry(form, "Precio compra", self.precio_compra_var, row=2)
		_build_labeled_entry(form, "Precio venta", self.precio_venta_var, row=3)
		_build_labeled_entry(form, "Stock", self.stock_var, row=4)

		buttons = ttk.Frame(form)
		buttons.grid(row=5, column=0, columnspan=2, pady=(12, 0), sticky="ew")
		buttons.columnconfigure((0, 1, 2), weight=1)

		ttk.Button(buttons, text="Guardar", command=self._save).grid(row=0, column=0, padx=4, sticky="ew")
		ttk.Button(buttons, text="Eliminar", command=self._delete).grid(row=0, column=1, padx=4, sticky="ew")
		ttk.Button(buttons, text="Limpiar", command=self._clear_form).grid(row=0, column=2, padx=4, sticky="ew")

	def refresh_list(self) -> None:
		for row in self.tree.get_children():
			self.tree.delete(row)
		for product in self.db.list_products():
			self.tree.insert(
				"",
				"end",
				iid=str(product["id"]),
				values=(
					product["nombre"],
					product["descripcion"],
					f"{product['precio_compra']:.2f}",
					f"{product['precio_venta']:.2f}",
					product["stock_actual"],
				),
			)

	def _load_selected(self) -> None:
		item = self.tree.selection()
		if not item:
			return
		product_id = int(item[0])
		values = self.tree.item(item[0], "values")
		self.product_id = product_id
		self.nombre_var.set(values[0])
		self.descripcion_var.set(values[1])
		self.precio_compra_var.set(values[2])
		self.precio_venta_var.set(values[3])
		self.stock_var.set(values[4])

	def _clear_form(self) -> None:
		self.product_id = None
		for var in (
			self.nombre_var,
			self.descripcion_var,
			self.precio_compra_var,
			self.precio_venta_var,
			self.stock_var,
		):
			var.set("")
		self.tree.selection_remove(self.tree.selection())

	def _save(self) -> None:
		try:
			nombre = self.nombre_var.get().strip()
			if not nombre:
				raise ValueError("El nombre es obligatorio.")
			descripcion = self.descripcion_var.get().strip()
			precio_compra = float(self.precio_compra_var.get() or 0)
			precio_venta = float(self.precio_venta_var.get() or 0)
			stock = int(self.stock_var.get() or 0)
			if precio_compra < 0 or precio_venta < 0:
				raise ValueError("Los precios no pueden ser negativos.")
			if stock < 0:
				raise ValueError("El stock no puede ser negativo.")
		except ValueError as exc:
			messagebox.showerror("Validacion", str(exc), parent=self)
			return

		if self.product_id:
			self.db.update_product(self.product_id, nombre, descripcion, precio_compra, precio_venta, stock)
			messagebox.showinfo("Productos", "Producto actualizado correctamente.", parent=self)
		else:
			self.db.create_product(nombre, descripcion, precio_compra, precio_venta, stock)
			messagebox.showinfo("Productos", "Producto creado correctamente.", parent=self)

		if self.on_products_changed:
			self.on_products_changed()
		self._clear_form()

	def _delete(self) -> None:
		if not self.product_id:
			messagebox.showwarning("Selecciona un registro", "Elegi un producto de la lista.", parent=self)
			return
		if messagebox.askyesno("Confirmar", "Eliminar el producto seleccionado?", parent=self):
			self.db.delete_product(self.product_id)
			if self.on_products_changed:
				self.on_products_changed()
			self._clear_form()
			messagebox.showinfo("Productos", "Producto eliminado.", parent=self)


class ContactsTab(ttk.Frame):
	"""CRUD generico para clientes y proveedores."""

	def __init__(
		self,
		master: tk.Misc,
		*,
		db: Any,
		entity_name: str,
		list_fn: Callable[[], List[Dict[str, Any]]],
		create_fn: Callable[..., int],
		update_fn: Callable[..., None],
		delete_fn: Callable[[int], None],
		on_data_changed: Optional[Callable[[], None]] = None,
	) -> None:
		super().__init__(master, padding=12)
		self.db = db
		self.entity_name = entity_name
		self.is_client = entity_name.lower() == "cliente"
		self.list_fn = list_fn
		self.create_fn = create_fn
		self.update_fn = update_fn
		self.delete_fn = delete_fn
		self.on_data_changed = on_data_changed
		self.record_id: Optional[int] = None
		self._build_layout()

	def _build_layout(self) -> None:
		self.columnconfigure(0, weight=3)
		self.columnconfigure(1, weight=2)

		table_frame = ttk.Frame(self)
		table_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
		table_frame.columnconfigure(0, weight=1)
		table_frame.rowconfigure(0, weight=1)

		if self.is_client:
			columns = ("nombre", "telefono", "email", "cuit", "fact", "iva")
		else:
			columns = ("nombre", "telefono", "email", "cuit")
		self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
		self.tree.heading("nombre", text="Nombre")
		self.tree.heading("telefono", text="Telefono")
		self.tree.heading("email", text="Email")
		self.tree.heading("cuit", text="CUIT / DNI")
		if self.is_client:
			self.tree.heading("fact", text="Facturacion")
			self.tree.heading("iva", text="IVA")
		self.tree.column("email", width=160)
		if self.is_client:
			self.tree.column("fact", width=120, anchor="center")
			self.tree.column("iva", width=160, anchor="w")
		self.tree.grid(row=0, column=0, sticky="nsew")

		scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
		self.tree.configure(yscrollcommand=scroll.set)
		scroll.grid(row=0, column=1, sticky="ns")
		self.tree.bind("<<TreeviewSelect>>", lambda _: self._load_selected())

		form = ttk.LabelFrame(self, text=f"Datos del {self.entity_name.lower()}", padding=12)
		form.grid(row=0, column=1, sticky="nsew")
		form.columnconfigure(1, weight=1)

		self.nombre_var = tk.StringVar()
		self.telefono_var = tk.StringVar()
		self.email_var = tk.StringVar()
		self.cuit_var = tk.StringVar()
		self.tipo_facturacion_var = tk.StringVar(value=FACTURACION_OPTIONS[1])
		self.condicion_iva_var = tk.StringVar(value=IVA_OPTIONS[0])

		_build_labeled_entry(form, "Nombre y apellido", self.nombre_var, row=0)
		_build_labeled_entry(form, "Telefono", self.telefono_var, row=1)
		_build_labeled_entry(form, "Email", self.email_var, row=2)
		_build_labeled_entry(form, "CUIT / DNI", self.cuit_var, row=3)

		if self.is_client:
			ttk.Label(form, text="Tipo de facturacion", style="Base.TLabel").grid(row=4, column=0, sticky="w", pady=4)
			self.fact_combo = ttk.Combobox(
				form,
				textvariable=self.tipo_facturacion_var,
				values=FACTURACION_OPTIONS,
				state="readonly",
			)
			self.fact_combo.grid(row=4, column=1, sticky="ew", padx=(8, 0), pady=4)

			ttk.Label(form, text="Condicion frente al IVA", style="Base.TLabel").grid(row=5, column=0, sticky="w", pady=4)
			self.iva_combo = ttk.Combobox(
				form,
				textvariable=self.condicion_iva_var,
				values=IVA_OPTIONS,
				state="readonly",
			)
			self.iva_combo.grid(row=5, column=1, sticky="ew", padx=(8, 0), pady=4)
			self.iva_combo.bind("<<ComboboxSelected>>", lambda _: self._sync_fact_options())
			row_buttons = 6
		else:
			row_buttons = 4

		buttons = ttk.Frame(form)
		buttons.grid(row=row_buttons, column=0, columnspan=2, pady=(12, 0), sticky="ew")
		buttons.columnconfigure((0, 1, 2), weight=1)
		ttk.Button(buttons, text="Guardar", command=self._save).grid(row=0, column=0, padx=4, sticky="ew")
		ttk.Button(buttons, text="Eliminar", command=self._delete).grid(row=0, column=1, padx=4, sticky="ew")
		ttk.Button(buttons, text="Limpiar", command=self._clear_form).grid(row=0, column=2, padx=4, sticky="ew")
		if self.is_client:
			self._sync_fact_options()

	def _sync_fact_options(self) -> None:
		if not self.is_client:
			return
		allowed = facturas_permitidas(self.condicion_iva_var.get())
		self.fact_combo["values"] = allowed
		if self.tipo_facturacion_var.get() not in allowed:
			self.tipo_facturacion_var.set(allowed[0] if allowed else "")

	def refresh_list(self) -> None:
		for row in self.tree.get_children():
			self.tree.delete(row)
		for record in self.list_fn():
			self.tree.insert(
				"",
				"end",
				iid=str(record["id"]),
				values=self._build_row_values(record),
			)

	def _build_row_values(self, record: Dict[str, Any]) -> Sequence[str]:
		base = [
			record["nombre_apellido"],
			record.get("telefono", ""),
			record.get("email", ""),
			record.get("cuit_dni", ""),
		]
		if self.is_client:
			base.append(record.get("tipo_facturacion", ""))
			base.append(record.get("condicion_iva", ""))
		return base

	def _load_selected(self) -> None:
		item = self.tree.selection()
		if not item:
			return
		self.record_id = int(item[0])
		values = self.tree.item(item[0], "values")
		self.nombre_var.set(values[0])
		self.telefono_var.set(values[1])
		self.email_var.set(values[2])
		self.cuit_var.set(values[3])
		if self.is_client:
			self.condicion_iva_var.set(values[5] or IVA_OPTIONS[0])
			self.tipo_facturacion_var.set(values[4] or FACTURACION_OPTIONS[1])
			self._sync_fact_options()

	def _clear_form(self) -> None:
		self.record_id = None
		for var in (self.nombre_var, self.telefono_var, self.email_var, self.cuit_var):
			var.set("")
		if self.is_client:
			self.tipo_facturacion_var.set(FACTURACION_OPTIONS[1])
			self.condicion_iva_var.set(IVA_OPTIONS[0])
			self._sync_fact_options()
		self.tree.selection_remove(self.tree.selection())

	def _save(self) -> None:
		nombre = self.nombre_var.get().strip()
		if not nombre:
			messagebox.showwarning("Validacion", "El nombre es obligatorio.", parent=self)
			return
		telefono = self.telefono_var.get().strip()
		email = self.email_var.get().strip()
		cuit = self.cuit_var.get().strip()
		if self.is_client:
			tipo_fact = self.tipo_facturacion_var.get() or FACTURACION_OPTIONS[1]
			cond_iva = self.condicion_iva_var.get() or IVA_OPTIONS[0]
			if not factura_es_valida(tipo_fact, cond_iva):
				messagebox.showerror(
					"Validacion",
					"El tipo de comprobante no coincide con la condicion de IVA seleccionada.",
					parent=self,
				)
				return
		else:
			tipo_fact = ""
			cond_iva = ""
		if self.record_id:
			if self.is_client:
				self.update_fn(self.record_id, nombre, telefono, email, cuit, tipo_fact, cond_iva)
			else:
				self.update_fn(self.record_id, nombre, telefono, email, cuit)
			messagebox.showinfo(self.entity_name, f"{self.entity_name} actualizado.", parent=self)
		else:
			if self.is_client:
				self.create_fn(nombre, telefono, email, cuit, tipo_fact, cond_iva)
			else:
				self.create_fn(nombre, telefono, email, cuit)
			messagebox.showinfo(self.entity_name, f"{self.entity_name} creado.", parent=self)
		if self.on_data_changed:
			self.on_data_changed()
		self._clear_form()

	def _delete(self) -> None:
		if not self.record_id:
			messagebox.showwarning("Selecciona un registro", "Elegi un registro de la lista.", parent=self)
			return
		if messagebox.askyesno("Confirmar", f"Eliminar el {self.entity_name.lower()} seleccionado?", parent=self):
			self.delete_fn(self.record_id)
			if self.on_data_changed:
				self.on_data_changed()
			self._clear_form()
			messagebox.showinfo(self.entity_name, "Registro eliminado.", parent=self)


class SalesTab(ttk.Frame):
	"""Modulo de ventas y ticket."""

	def __init__(self, master: tk.Misc, *, db: Any, user: Dict[str, Any]) -> None:
		super().__init__(master, padding=12)
		self.db = db
		self.user = user
		self.cart: List[Dict[str, Any]] = []
		self.cart_total = tk.StringVar(value="0.00")
		self.cart_subtotal = 0.0
		self.clients: List[Dict[str, Any]] = []
		self.products: List[Dict[str, Any]] = []
		self.facturacion_var = tk.StringVar(value=FACTURACION_OPTIONS[1])
		self.iva_condition_var = tk.StringVar(value=IVA_OPTIONS[0])
		self._build_layout()

	def _build_layout(self) -> None:
		self.columnconfigure(0, weight=2)
		self.columnconfigure(1, weight=3)

		left = ttk.Frame(self)
		left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
		left.columnconfigure(0, weight=1)
		left.rowconfigure(0, weight=1)

		self.products_tree = ttk.Treeview(
			left,
			columns=("nombre", "precio", "stock"),
			show="headings",
			height=12,
		)
		self.products_tree.heading("nombre", text="Producto")
		self.products_tree.heading("precio", text="P. Venta")
		self.products_tree.heading("stock", text="Stock")
		self.products_tree.column("precio", width=80, anchor="e")
		self.products_tree.column("stock", width=60, anchor="center")
		self.products_tree.grid(row=0, column=0, sticky="nsew")
		scroll = ttk.Scrollbar(left, orient="vertical", command=self.products_tree.yview)
		self.products_tree.configure(yscrollcommand=scroll.set)
		scroll.grid(row=0, column=1, sticky="ns")

		form = ttk.LabelFrame(left, text="Agregar al carrito", padding=8)
		form.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
		form.columnconfigure(1, weight=1)
		ttk.Label(form, text="Cantidad", style="Base.TLabel").grid(row=0, column=0, padx=(0, 8))
		self.quantity_var = tk.StringVar(value="1")
		ttk.Spinbox(form, from_=1, to=999, textvariable=self.quantity_var, width=8).grid(row=0, column=1, sticky="w")
		ttk.Button(form, text="Agregar", command=self._add_to_cart).grid(row=0, column=2, padx=(8, 0))

		right = ttk.Frame(self)
		right.grid(row=0, column=1, sticky="nsew")
		right.columnconfigure(0, weight=1)
		right.rowconfigure(0, weight=1)

		self.cart_tree = ttk.Treeview(
			right,
			columns=("producto", "cantidad", "precio", "subtotal"),
			show="headings",
			height=12,
		)
		for col, text, width in (
			("producto", "Producto", 160),
			("cantidad", "Cant.", 60),
			("precio", "Precio", 80),
			("subtotal", "Subtotal", 90),
		):
			self.cart_tree.heading(col, text=text)
			self.cart_tree.column(col, width=width, anchor="center" if col == "cantidad" else "e")
		self.cart_tree.column("producto", anchor="w")
		self.cart_tree.grid(row=0, column=0, sticky="nsew")

		scroll_cart = ttk.Scrollbar(right, orient="vertical", command=self.cart_tree.yview)
		self.cart_tree.configure(yscrollcommand=scroll_cart.set)
		scroll_cart.grid(row=0, column=1, sticky="ns")

		cart_buttons = ttk.Frame(right)
		cart_buttons.grid(row=1, column=0, columnspan=2, pady=8, sticky="ew")
		cart_buttons.columnconfigure((0, 1), weight=1)
		ttk.Button(cart_buttons, text="Quitar seleccionado", command=self._remove_selected).grid(row=0, column=0, padx=4, sticky="ew")
		ttk.Button(cart_buttons, text="Vaciar carrito", command=self._clear_cart).grid(row=0, column=1, padx=4, sticky="ew")

		footer = ttk.LabelFrame(right, text="Confirmar venta", padding=12)
		footer.grid(row=2, column=0, columnspan=2, sticky="ew")
		footer.columnconfigure(1, weight=1)

		ttk.Label(footer, text="Cliente", style="Base.TLabel").grid(row=0, column=0, sticky="w")
		self.client_var = tk.StringVar()
		self.client_combo = ttk.Combobox(footer, textvariable=self.client_var, state="readonly")
		self.client_combo.grid(row=0, column=1, sticky="ew", padx=(8, 0))
		self.client_combo.bind("<<ComboboxSelected>>", lambda _: self._on_client_change())

		ttk.Label(footer, text="Tipo comprobante", style="Base.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
		self.fact_combo = ttk.Combobox(
			footer,
			textvariable=self.facturacion_var,
			state="readonly",
			values=FACTURACION_OPTIONS,
		)
		self.fact_combo.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(8, 0))

		ttk.Label(footer, text="Condicion IVA", style="Base.TLabel").grid(row=2, column=0, sticky="w")
		self.iva_combo = ttk.Combobox(
			footer,
			textvariable=self.iva_condition_var,
			state="readonly",
			values=IVA_OPTIONS,
		)
		self.iva_combo.grid(row=2, column=1, sticky="ew", padx=(8, 0))
		self.iva_combo.bind("<<ComboboxSelected>>", lambda _: self._on_sales_iva_change())

		total_frame = ttk.Frame(footer)
		total_frame.grid(row=3, column=0, columnspan=2, pady=(12, 0), sticky="ew")
		ttk.Label(total_frame, text="Total:", style="Base.TLabel").pack(side="left")
		ttk.Label(total_frame, textvariable=self.cart_total, font=("Segoe UI", 14, "bold")).pack(side="right")

		ttk.Button(footer, text="Confirmar venta", command=self._confirm_sale).grid(
			row=4, column=0, columnspan=2, pady=(12, 0), sticky="ew"
		)
		self._sync_sales_fact_options()

	def refresh_products(self) -> None:
		self.products = self.db.list_products()
		for row in self.products_tree.get_children():
			self.products_tree.delete(row)
		for product in self.products:
			self.products_tree.insert(
				"",
				"end",
				iid=str(product["id"]),
				values=(
					product["nombre"],
					f"{product['precio_venta']:.2f}",
					product["stock_actual"],
				),
			)

	def refresh_clients(self) -> None:
		self.clients = sorted(
			self.db.list_clients(),
			key=lambda c: (0 if c["nombre_apellido"].lower() == GENERIC_CLIENT_NAME.lower() else 1, c["nombre_apellido"]),
		)
		display_values = [f"{c['id']} - {c['nombre_apellido']}" for c in self.clients]
		self.client_combo["values"] = display_values
		if display_values:
			if self.client_var.get() not in display_values:
				self.client_var.set(display_values[0])
		else:
			self.client_var.set("")
		self._on_client_change()

	def _on_client_change(self) -> None:
		client = self._get_selected_client()
		if client:
			self.iva_condition_var.set(client.get("condicion_iva", IVA_OPTIONS[0]))
			self.facturacion_var.set(client.get("tipo_facturacion", FACTURACION_OPTIONS[1]))
		else:
			self.facturacion_var.set(FACTURACION_OPTIONS[1])
			self.iva_condition_var.set(IVA_OPTIONS[0])
		self._sync_sales_fact_options()
		self._update_total_label()

	def _get_selected_client(self) -> Optional[Dict[str, Any]]:
		if not self.client_var.get():
			return None
		try:
			client_id = int(self.client_var.get().split(" - ")[0])
		except (ValueError, IndexError):
			return None
		return next((c for c in self.clients if c["id"] == client_id), None)

	def _resolve_iva_rate(self) -> float:
		return IVA_CONDITION_TO_RATE.get(self.iva_condition_var.get(), 0.21)

	def _sync_sales_fact_options(self) -> None:
		allowed = facturas_permitidas(self.iva_condition_var.get())
		self.fact_combo["values"] = allowed
		if self.facturacion_var.get() not in allowed:
			self.facturacion_var.set(allowed[0] if allowed else "")

	def _on_sales_iva_change(self) -> None:
		self._sync_sales_fact_options()
		self._update_total_label()

	def _add_to_cart(self) -> None:
		selection = self.products_tree.selection()
		if not selection:
			messagebox.showwarning("Selecciona un producto", "Elegi un producto para agregar al carrito.", parent=self)
			return
		product_id = int(selection[0])
		product = next((p for p in self.products if p["id"] == product_id), None)
		if not product:
			return
		try:
			cantidad = int(self.quantity_var.get())
			if cantidad <= 0:
				raise ValueError
		except ValueError:
			messagebox.showerror("Cantidad invalida", "Ingresa una cantidad valida.", parent=self)
			return
		if cantidad > product["stock_actual"]:
			messagebox.showerror("Stock insuficiente", "No hay stock disponible para esa cantidad.", parent=self)
			return
		existing = next((item for item in self.cart if item["product_id"] == product_id), None)
		if existing:
			if existing["quantity"] + cantidad > product["stock_actual"]:
				messagebox.showerror("Stock insuficiente", "Esa cantidad supera el stock.", parent=self)
				return
			existing["quantity"] += cantidad
		else:
			self.cart.append(
				{
					"product_id": product_id,
					"name": product["nombre"],
					"price": float(product["precio_venta"]),
					"quantity": cantidad,
				}
			)
		self._sync_cart()

	def _remove_selected(self) -> None:
		selection = self.cart_tree.selection()
		if not selection:
			return
		item_id = int(selection[0])
		self.cart = [item for item in self.cart if item["product_id"] != item_id]
		self._sync_cart()

	def _clear_cart(self) -> None:
		self.cart.clear()
		self._sync_cart()

	def _sync_cart(self) -> None:
		for row in self.cart_tree.get_children():
			self.cart_tree.delete(row)
		subtotal = 0.0
		for item in self.cart:
			subtotal_item = item["price"] * item["quantity"]
			subtotal += subtotal_item
			self.cart_tree.insert(
				"",
				"end",
				iid=str(item["product_id"]),
				values=(
					item["name"],
					item["quantity"],
					f"{item['price']:.2f}",
					f"{subtotal_item:.2f}",
				),
			)
		self.cart_subtotal = subtotal
		self._update_total_label()

	def _update_total_label(self) -> None:
		total = self.cart_subtotal + (self.cart_subtotal * self._resolve_iva_rate())
		self.cart_total.set(f"{total:.2f}")

	def _confirm_sale(self) -> None:
		if not self.cart:
			messagebox.showwarning("Carrito vacio", "Agrega productos antes de confirmar.", parent=self)
			return
		if not self.client_var.get():
			messagebox.showwarning("Cliente requerido", "Selecciona un cliente.", parent=self)
			return
		client = self._get_selected_client()
		if client is None:
			messagebox.showerror("Cliente invalido", "Selecciona un cliente valido.", parent=self)
			return
		client_id = client["id"]
		tipo_comprobante = self.facturacion_var.get() or FACTURACION_OPTIONS[1]
		iva_rate = self._resolve_iva_rate()
		if not factura_es_valida(tipo_comprobante, self.iva_condition_var.get()):
			messagebox.showerror(
				"Validacion",
				"El tipo de comprobante seleccionado no es valido para la condicion de IVA del cliente.",
				parent=self,
			)
			return
		try:
			sale = self.db.create_sale(
				self.cart,
				client_id,
				self.user["id"],
				tipo_comprobante=tipo_comprobante,
				alicuota_iva=iva_rate,
			)
		except ValueError as exc:
			messagebox.showerror("Venta", str(exc), parent=self)
			return
		self.cart.clear()
		self._sync_cart()
		self.refresh_products()
		iva_porcentaje = sale["alicuota_iva"] * 100
		ticket_lines = [
			"Simply Market - Comprobante de venta",
			f"Fecha: {sale['fecha_hora']}",
			f"Cliente: {client['nombre_apellido']}",
			f"Comprobante: {sale['tipo_comprobante']} - IVA {iva_porcentaje:.2f}%",
			"----------------------------------------",
		]
		for item in sale["items"]:
			ticket_lines.append(
				f"- {item['nombre']} x{item['cantidad']} @ {item['precio_unitario']:.2f} = {item['subtotal']:.2f}"
			)
		ticket_lines.extend(
			[
				"----------------------------------------",
				f"Subtotal: ${sale['subtotal']:.2f}",
				f"IVA ({iva_porcentaje:.2f}%): ${sale['iva']:.2f}",
				f"Total: ${sale['total']:.2f}",
			]
		)
		ticket_text = "\n".join(ticket_lines)
		messagebox.showinfo("Venta confirmada", ticket_text, parent=self)
		print_service.print_ticket(ticket_text, prefix="venta")


class ProductQuickCreateDialog(tk.Toplevel):
	"""Dialogo rapido para crear productos desde Compras."""

	def __init__(self, master: tk.Misc, *, default_cost: float = 0.0) -> None:
		super().__init__(master)
		self.title("Nuevo producto")
		self.resizable(False, False)
		self.transient(master.winfo_toplevel())
		self.grab_set()
		self.result: Optional[Dict[str, Any]] = None
		self.default_cost = max(default_cost, 0.0)
		self.nombre_var = tk.StringVar()
		self.descripcion_var = tk.StringVar()
		self.precio_compra_var = tk.StringVar(value=f"{self.default_cost:.2f}" if self.default_cost else "")
		self.precio_venta_var = tk.StringVar()
		self._build_ui()
		self.protocol("WM_DELETE_WINDOW", self._on_cancel)
		self.bind("<Return>", lambda _: self._on_submit())
		self.bind("<Escape>", lambda _: self._on_cancel())

	def _build_ui(self) -> None:
		self.columnconfigure(1, weight=1)
		ttk.Label(self, text="Nombre", style="Base.TLabel").grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))
		ttk.Entry(self, textvariable=self.nombre_var).grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=(12, 4))

		ttk.Label(self, text="Descripcion", style="Base.TLabel").grid(row=1, column=0, sticky="w", padx=12, pady=4)
		ttk.Entry(self, textvariable=self.descripcion_var).grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=4)

		ttk.Label(self, text="Precio compra", style="Base.TLabel").grid(row=2, column=0, sticky="w", padx=12, pady=4)
		ttk.Entry(self, textvariable=self.precio_compra_var).grid(row=2, column=1, sticky="ew", padx=(0, 12), pady=4)

		ttk.Label(self, text="Precio venta", style="Base.TLabel").grid(row=3, column=0, sticky="w", padx=12, pady=4)
		ttk.Entry(self, textvariable=self.precio_venta_var).grid(row=3, column=1, sticky="ew", padx=(0, 12), pady=4)

		ttk.Label(
			self,
			text="El stock se actualizara automaticamente con la compra.",
			style="Base.TLabel",
		).grid(row=4, column=0, columnspan=2, sticky="w", padx=12, pady=(4, 0))

		buttons = ttk.Frame(self)
		buttons.grid(row=5, column=0, columnspan=2, pady=12, padx=12, sticky="ew")
		buttons.columnconfigure((0, 1), weight=1)
		ttk.Button(buttons, text="Cancelar", command=self._on_cancel).grid(row=0, column=0, padx=4, sticky="ew")
		ttk.Button(buttons, text="Crear", command=self._on_submit).grid(row=0, column=1, padx=4, sticky="ew")

	def _on_submit(self) -> None:
		nombre = self.nombre_var.get().strip()
		if not nombre:
			messagebox.showerror("Productos", "Ingresa un nombre para el producto.", parent=self)
			return
		descripcion = self.descripcion_var.get().strip()
		try:
			precio_compra = float(self.precio_compra_var.get() or 0)
			precio_venta = float(self.precio_venta_var.get() or 0)
			if precio_compra < 0 or precio_venta < 0:
				raise ValueError
		except ValueError:
			messagebox.showerror("Productos", "Revisa los valores de precio.", parent=self)
			return
		self.result = {
			"nombre": nombre,
			"descripcion": descripcion,
			"precio_compra": precio_compra,
			"precio_venta": precio_venta,
		}
		self.destroy()

	def _on_cancel(self) -> None:
		self.result = None
		self.destroy()


class PurchasesTab(ttk.Frame):
	"""Modulo para registrar compras e ingresos de stock."""

	def __init__(
		self,
		master: tk.Misc,
		*,
		db: Any,
		on_products_changed: Optional[Callable[[], None]] = None,
	) -> None:
		super().__init__(master, padding=12)
		self.db = db
		self.on_products_changed = on_products_changed
		self.products: List[Dict[str, Any]] = []
		self.providers: List[Dict[str, Any]] = []
		self.purchase_iva_var = tk.StringVar(value=list(PURCHASE_IVA_CHOICES.keys())[0])
		self._build_layout()

	def _build_layout(self) -> None:
		self.columnconfigure(0, weight=1)

		form = ttk.LabelFrame(self, text="Registrar compra", padding=12)
		form.grid(row=0, column=0, sticky="ew")
		form.columnconfigure(1, weight=1)
		form.columnconfigure(2, weight=0)

		self.provider_var = tk.StringVar()
		self.product_var = tk.StringVar()
		self.cantidad_var = tk.StringVar(value="1")
		self.costo_var = tk.StringVar(value="0.00")

		ttk.Label(form, text="Proveedor", style="Base.TLabel").grid(row=0, column=0, sticky="w")
		self.provider_combo = ttk.Combobox(form, textvariable=self.provider_var, state="readonly")
		self.provider_combo.grid(row=0, column=1, sticky="ew", padx=(8, 0))

		ttk.Label(form, text="Producto", style="Base.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
		self.product_combo = ttk.Combobox(form, textvariable=self.product_var, state="readonly")
		self.product_combo.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(8, 0))
		ttk.Button(form, text="Nuevo producto", command=self._open_new_product_dialog).grid(
			row=1, column=2, padx=(8, 0), pady=(8, 0)
		)

		_build_labeled_entry(form, "Cantidad", self.cantidad_var, row=2)
		_build_labeled_entry(form, "Costo unitario", self.costo_var, row=3)

		ttk.Label(form, text="IVA compra", style="Base.TLabel").grid(row=4, column=0, sticky="w", pady=4)
		self.iva_compra_combo = ttk.Combobox(
			form,
			textvariable=self.purchase_iva_var,
			state="readonly",
			values=list(PURCHASE_IVA_CHOICES.keys()),
		)
		self.iva_compra_combo.grid(row=4, column=1, sticky="ew", padx=(8, 0), pady=4)

		ttk.Button(form, text="Registrar compra", command=self._record_purchase).grid(
			row=5, column=0, columnspan=2, pady=(12, 0), sticky="ew"
		)

		history = ttk.LabelFrame(self, text="Ultimas compras", padding=12)
		history.grid(row=1, column=0, pady=(12, 0), sticky="nsew")
		history.columnconfigure(0, weight=1)
		history.rowconfigure(0, weight=1)

		self.history_tree = ttk.Treeview(
			history,
			columns=("fecha", "proveedor", "producto", "cantidad", "subtotal", "iva", "total"),
			show="headings",
			height=8,
		)
		for col, text, width in (
			("fecha", "Fecha", 130),
			("proveedor", "Proveedor", 140),
			("producto", "Producto", 140),
			("cantidad", "Cant.", 60),
			("subtotal", "Subtotal", 80),
			("iva", "IVA", 70),
			("total", "Total", 80),
		):
			self.history_tree.heading(col, text=text)
			self.history_tree.column(col, width=width, anchor="center" if col == "cantidad" else "w")
		for money_col in ("subtotal", "iva", "total"):
			self.history_tree.column(money_col, anchor="e")
		self.history_tree.column("cantidad", anchor="center")
		self.history_tree.grid(row=0, column=0, sticky="nsew")

		scroll = ttk.Scrollbar(history, orient="vertical", command=self.history_tree.yview)
		self.history_tree.configure(yscrollcommand=scroll.set)
		scroll.grid(row=0, column=1, sticky="ns")

	def refresh_products(self) -> None:
		self.products = self.db.list_products()
		values = [f"{p['id']} - {p['nombre']}" for p in self.products]
		self.product_combo["values"] = values
		if values:
			if self.product_var.get() not in values:
				self.product_var.set(values[0])
		else:
			self.product_var.set("")

	def refresh_providers(self) -> None:
		self.providers = self.db.list_providers()
		values = [f"{p['id']} - {p['nombre_apellido']}" for p in self.providers]
		self.provider_combo["values"] = values
		if values:
			if self.provider_var.get() not in values:
				self.provider_var.set(values[0])
		else:
			self.provider_var.set("")

	def refresh_history(self) -> None:
		for row in self.history_tree.get_children():
			self.history_tree.delete(row)
		for compra in self.db.get_recent_purchases(limit=15):
			self.history_tree.insert(
				"",
				"end",
				values=(
					compra["fecha_hora"],
					compra["proveedor"],
					compra["producto"],
					compra["cantidad"],
					f"{compra.get('subtotal', 0):.2f}",
					f"{compra.get('iva', 0):.2f}",
					f"{compra['total']:.2f}",
				),
			)

	def _record_purchase(self) -> None:
		if not self.provider_var.get():
			messagebox.showwarning("Datos incompletos", "Elegi un proveedor.", parent=self)
			return
		if not self.product_var.get():
			if messagebox.askyesno(
				"Producto requerido",
				"El producto no existe. Queres crear uno ahora?",
				parent=self,
			):
				self._open_new_product_dialog()
			return
		try:
			provider_id = int(self.provider_var.get().split(" - ")[0])
			product_id = int(self.product_var.get().split(" - ")[0])
			cantidad = int(self.cantidad_var.get())
			costo = float(self.costo_var.get())
			if cantidad <= 0 or costo < 0:
				raise ValueError
		except ValueError:
			messagebox.showerror("Validacion", "Ingresa valores validos para cantidad y costo.", parent=self)
			return
		iva_rate = PURCHASE_IVA_CHOICES.get(self.purchase_iva_var.get(), 0.21)
		try:
			purchase = self.db.record_purchase(
				product_id,
				provider_id,
				cantidad,
				costo,
				alicuota_iva=iva_rate,
			)
		except ValueError as exc:
			messagebox.showerror("Compras", str(exc), parent=self)
			return
		proveedor = next((p for p in self.providers if p["id"] == provider_id), {"nombre_apellido": "Proveedor"})
		producto = next((p for p in self.products if p["id"] == product_id), {"nombre": "Producto"})
		iva_percent = iva_rate * 100
		ticket_lines = [
			"Simply Market - Registro de compra",
			f"Fecha: {purchase['fecha_hora']}",
			f"Proveedor: {proveedor['nombre_apellido']}",
			f"Producto: {producto['nombre']}",
			f"Cantidad: {cantidad}",
			f"Costo unitario: ${costo:.2f}",
			"----------------------------------------",
			f"Subtotal: ${purchase['subtotal']:.2f}",
			f"IVA ({iva_percent:.2f}%): ${purchase['iva']:.2f}",
			f"Total: ${purchase['total']:.2f}",
		]
		ticket_text = "\n".join(ticket_lines)
		messagebox.showinfo("Compras", ticket_text, parent=self)
		print_service.print_ticket(ticket_text, prefix="compra")
		if self.on_products_changed:
			self.on_products_changed()
		self.refresh_history()

	def _open_new_product_dialog(self) -> None:
		try:
			default_cost = float(self.costo_var.get())
		except ValueError:
			default_cost = 0.0
		dialog = ProductQuickCreateDialog(self, default_cost=default_cost)
		self.wait_window(dialog)
		if not dialog.result:
			return
		data = dialog.result
		new_product_id = self.db.create_product(
			data["nombre"],
			data["descripcion"],
			data["precio_compra"],
			data["precio_venta"],
			0,
		)
		messagebox.showinfo("Productos", "Producto creado correctamente.", parent=self)
		if self.on_products_changed:
			self.on_products_changed()
		else:
			self.refresh_products()
		self._set_product_selection(new_product_id)

	def _set_product_selection(self, product_id: int) -> None:
		value = next((f"{p['id']} - {p['nombre']}" for p in self.products if p["id"] == product_id), None)
		if value:
			self.product_var.set(value)


class UsersTab(ttk.Frame):
	"""CRUD de usuarios (solo administradores)."""

	def __init__(
		self,
		master: tk.Misc,
		*,
		db: Any,
		current_user_id: int,
	) -> None:
		super().__init__(master, padding=12)
		self.db = db
		self.current_user_id = current_user_id
		self.user_id: Optional[int] = None
		self.username_var = tk.StringVar()
		self.password_var = tk.StringVar()
		self.role_var = tk.StringVar(value=USER_ROLES[0])
		self._build_layout()
		self.refresh_list()

	def _build_layout(self) -> None:
		self.columnconfigure(0, weight=3)
		self.columnconfigure(1, weight=2)

		table_frame = ttk.Frame(self)
		table_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
		table_frame.columnconfigure(0, weight=1)
		table_frame.rowconfigure(0, weight=1)

		self.tree = ttk.Treeview(
			table_frame,
			columns=("username", "rol"),
			show="headings",
			height=12,
		)
		self.tree.heading("username", text="Usuario")
		self.tree.heading("rol", text="Rol")
		self.tree.column("username", width=160)
		self.tree.column("rol", width=90, anchor="center")
		self.tree.grid(row=0, column=0, sticky="nsew")

		scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
		self.tree.configure(yscrollcommand=scroll.set)
		scroll.grid(row=0, column=1, sticky="ns")
		self.tree.bind("<<TreeviewSelect>>", lambda _: self._load_selected())

		form = ttk.LabelFrame(self, text="Datos del usuario", padding=12)
		form.grid(row=0, column=1, sticky="nsew")
		form.columnconfigure(1, weight=1)

		_build_labeled_entry(form, "Usuario", self.username_var, row=0)
		ttk.Label(form, text="Contraseña (dejar vacio para mantener)", style="Base.TLabel").grid(row=1, column=0, sticky="w", pady=4)
		password_entry = ttk.Entry(form, textvariable=self.password_var, show="*")
		password_entry.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=4)

		ttk.Label(form, text="Rol", style="Base.TLabel").grid(row=2, column=0, sticky="w", pady=4)
		self.role_combo = ttk.Combobox(form, textvariable=self.role_var, state="readonly", values=USER_ROLES)
		self.role_combo.grid(row=2, column=1, sticky="ew", padx=(8, 0), pady=4)

		buttons = ttk.Frame(form)
		buttons.grid(row=3, column=0, columnspan=2, pady=(12, 0), sticky="ew")
		buttons.columnconfigure((0, 1, 2), weight=1)
		ttk.Button(buttons, text="Guardar", command=self._save).grid(row=0, column=0, padx=4, sticky="ew")
		ttk.Button(buttons, text="Eliminar", command=self._delete).grid(row=0, column=1, padx=4, sticky="ew")
		ttk.Button(buttons, text="Limpiar", command=self._clear_form).grid(row=0, column=2, padx=4, sticky="ew")

	def refresh_list(self) -> None:
		for row in self.tree.get_children():
			self.tree.delete(row)
		for user in self.db.list_users():
			self.tree.insert(
				"",
				"end",
				iid=str(user["id"]),
				values=(user["username"], user["rol"]),
			)

	def _load_selected(self) -> None:
		selection = self.tree.selection()
		if not selection:
			return
		self.user_id = int(selection[0])
		username, rol = self.tree.item(selection[0], "values")
		self.username_var.set(username)
		self.role_var.set(rol)
		self.password_var.set("")

	def _clear_form(self) -> None:
		self.user_id = None
		self.username_var.set("")
		self.password_var.set("")
		self.role_var.set(USER_ROLES[0])
		self.tree.selection_remove(self.tree.selection())

	def _save(self) -> None:
		username = self.username_var.get().strip()
		password = self.password_var.get()
		rol = self.role_var.get()
		try:
			if self.user_id:
				self.db.update_user(self.user_id, username, rol, password or None)
				messagebox.showinfo("Usuarios", "Usuario actualizado.", parent=self)
			else:
				if not password:
					raise ValueError("Ingresá una contraseña para el nuevo usuario.")
				self.db.create_user(username, password, rol)
				messagebox.showinfo("Usuarios", "Usuario creado.", parent=self)
		except ValueError as exc:
			messagebox.showerror("Usuarios", str(exc), parent=self)
			return
		self.refresh_list()
		self._clear_form()

	def _delete(self) -> None:
		if not self.user_id:
			messagebox.showwarning("Selecciona un registro", "Elegí un usuario de la lista.", parent=self)
			return
		if self.user_id == self.current_user_id:
			messagebox.showwarning("Acción no permitida", "No podes eliminar tu propia cuenta.", parent=self)
			return
		if not messagebox.askyesno("Confirmar", "Eliminar el usuario seleccionado?", parent=self):
			return
		try:
			self.db.delete_user(self.user_id)
		except ValueError as exc:
			messagebox.showerror("Usuarios", str(exc), parent=self)
			return
		messagebox.showinfo("Usuarios", "Usuario eliminado.", parent=self)
		self.refresh_list()
		self._clear_form()


def _build_labeled_entry(parent: ttk.Frame, label: str, variable: tk.StringVar, *, row: int) -> None:
	ttk.Label(parent, text=label, style="Base.TLabel").grid(row=row, column=0, sticky="w", pady=4)
	entry = ttk.Entry(parent, textvariable=variable)
	entry.grid(row=row, column=1, sticky="ew", padx=(8, 0), pady=4)
