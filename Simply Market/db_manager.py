"""Capa de acceso a datos para Simply Market."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "database" / "simply_market.db"
DEFAULT_IVA_RATE = 0.21
USER_ROLES = ("admin", "vendedor")


def get_connection() -> sqlite3.Connection:
	conn = sqlite3.connect(DATABASE_PATH)
	conn.row_factory = sqlite3.Row
	return conn


def init_db() -> None:
	DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
	with get_connection() as conn:
		cursor = conn.cursor()
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS usuarios(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				username TEXT UNIQUE NOT NULL,
				password TEXT NOT NULL,
				rol TEXT NOT NULL DEFAULT 'vendedor'
			)
			"""
		)
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS productos(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				nombre TEXT NOT NULL,
				descripcion TEXT,
				precio_compra REAL NOT NULL DEFAULT 0,
				precio_venta REAL NOT NULL DEFAULT 0,
				stock_actual INTEGER NOT NULL DEFAULT 0
			)
			"""
		)
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS clientes(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				nombre_apellido TEXT NOT NULL,
				telefono TEXT,
				email TEXT,
				cuit_dni TEXT,
				tipo_facturacion TEXT NOT NULL DEFAULT 'Factura B',
				condicion_iva TEXT NOT NULL DEFAULT 'Consumidor Final'
			)
			"""
		)
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS proveedores(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				nombre_apellido TEXT NOT NULL,
				telefono TEXT,
				email TEXT,
				cuit_dni TEXT
			)
			"""
		)
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS ventas(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				fecha_hora TEXT NOT NULL,
				id_cliente INTEGER NOT NULL,
				id_vendedor INTEGER NOT NULL,
				tipo_comprobante TEXT NOT NULL DEFAULT 'Factura B',
				alicuota_iva REAL NOT NULL DEFAULT 0.21,
				subtotal REAL NOT NULL DEFAULT 0,
				iva REAL NOT NULL DEFAULT 0,
				total REAL NOT NULL,
				FOREIGN KEY(id_cliente) REFERENCES clientes(id),
				FOREIGN KEY(id_vendedor) REFERENCES usuarios(id)
			)
			"""
		)
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS detalle_ventas(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				id_venta INTEGER NOT NULL,
				id_producto INTEGER NOT NULL,
				cantidad INTEGER NOT NULL,
				precio_unitario REAL NOT NULL,
				FOREIGN KEY(id_venta) REFERENCES ventas(id),
				FOREIGN KEY(id_producto) REFERENCES productos(id)
			)
			"""
		)
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS compras(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				fecha_hora TEXT NOT NULL,
				id_proveedor INTEGER NOT NULL,
				id_producto INTEGER NOT NULL,
				cantidad INTEGER NOT NULL,
				costo_unitario REAL NOT NULL,
				subtotal REAL NOT NULL DEFAULT 0,
				iva REAL NOT NULL DEFAULT 0,
				total REAL NOT NULL,
				FOREIGN KEY(id_proveedor) REFERENCES proveedores(id),
				FOREIGN KEY(id_producto) REFERENCES productos(id)
			)
			"""
		)
		_ensure_client_columns(cursor)
		_ensure_sales_columns(cursor)
		_ensure_purchase_columns(cursor)
		_seed_data(cursor)
		conn.commit()


def _seed_data(cursor: sqlite3.Cursor) -> None:
	usuarios_existentes = cursor.execute("SELECT COUNT(*) as c FROM usuarios").fetchone()["c"]
	if usuarios_existentes == 0:
		cursor.executemany(
			"INSERT INTO usuarios(username, password, rol) VALUES (?, ?, ?)",
			[
				("admin", "admin", "admin"),
				("user", "user", "vendedor"),
			],
		)

	clientes_existentes = cursor.execute("SELECT COUNT(*) as c FROM clientes").fetchone()["c"]
	if clientes_existentes == 0:
		cursor.execute(
			"""
			INSERT INTO clientes(nombre_apellido, telefono, email, cuit_dni, tipo_facturacion, condicion_iva)
			VALUES (?, ?, ?, ?, ?, ?)
			""",
			("Particular", "", "", "0", "Factura B", "Consumidor Final"),
		)
	_ensure_particular_client(cursor)

	proveedores_existentes = cursor.execute("SELECT COUNT(*) as c FROM proveedores").fetchone()["c"]
	if proveedores_existentes == 0:
		cursor.execute(
			"""
			INSERT INTO proveedores(nombre_apellido, telefono, email, cuit_dni)
			VALUES (?, ?, ?, ?)
			""",
			("Proveedor Generico", "", "", "0"),
		)


def _ensure_particular_client(cursor: sqlite3.Cursor) -> None:
	exists = cursor.execute(
		"SELECT 1 FROM clientes WHERE nombre_apellido = ?", ("Particular",)
	).fetchone()
	if exists is None:
		cursor.execute(
			"""
			INSERT INTO clientes(nombre_apellido, telefono, email, cuit_dni, tipo_facturacion, condicion_iva)
			VALUES (?, ?, ?, ?, ?, ?)
			""",
			("Particular", "", "", "0", "Factura B", "Consumidor Final"),
		)


def authenticate_user(username: str, password: str) -> Dict[str, Any] | None:
	with get_connection() as conn:
		row = conn.execute(
			"""
			SELECT id, username, rol
			FROM usuarios
			WHERE username = ? AND password = ?
			""",
			(username, password),
		).fetchone()
		return dict(row) if row else None


def list_users() -> List[Dict[str, Any]]:
	with get_connection() as conn:
		rows = conn.execute(
			"""
			SELECT id, username, rol
			FROM usuarios
			ORDER BY username ASC
			"""
		).fetchall()
	return [dict(r) for r in rows]


def create_user(username: str, password: str, rol: str) -> int:
	if not username or not password:
		raise ValueError("Usuario y contraseña son obligatorios.")
	if rol not in USER_ROLES:
		raise ValueError("Rol inválido.")
	with get_connection() as conn:
		cursor = conn.cursor()
		try:
			cursor.execute(
				"INSERT INTO usuarios(username, password, rol) VALUES (?, ?, ?)",
				(username, password, rol),
			)
		except sqlite3.IntegrityError as exc:
			raise ValueError("El usuario ya existe.") from exc
		conn.commit()
		return cursor.lastrowid


def update_user(user_id: int, username: str, rol: str, password: str | None = None) -> None:
	if not username:
		raise ValueError("El nombre de usuario es obligatorio.")
	if rol not in USER_ROLES:
		raise ValueError("Rol inválido.")
	with get_connection() as conn:
		params: List[Any]
		if password:
			params = [username, password, rol, user_id]
			query = "UPDATE usuarios SET username = ?, password = ?, rol = ? WHERE id = ?"
		else:
			params = [username, rol, user_id]
			query = "UPDATE usuarios SET username = ?, rol = ? WHERE id = ?"
		try:
			conn.execute(query, params)
		except sqlite3.IntegrityError as exc:
			raise ValueError("El usuario ya existe.") from exc
		conn.commit()


def delete_user(user_id: int) -> None:
	with get_connection() as conn:
		cursor = conn.cursor()
		row = cursor.execute("SELECT rol FROM usuarios WHERE id = ?", (user_id,)).fetchone()
		if row is None:
			return
		if row["rol"] == "admin":
			count_admins = cursor.execute(
				"SELECT COUNT(*) as c FROM usuarios WHERE rol = 'admin' AND id != ?",
				(user_id,),
			).fetchone()["c"]
			if count_admins == 0:
				raise ValueError("Debe existir al menos un administrador.")
		cursor.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
		conn.commit()


def list_products() -> List[Dict[str, Any]]:
	with get_connection() as conn:
		rows = conn.execute(
			"""
			SELECT id, nombre, descripcion, precio_compra, precio_venta, stock_actual
			FROM productos
			ORDER BY nombre ASC
			"""
		).fetchall()
	return [dict(r) for r in rows]


def create_product(
	nombre: str,
	descripcion: str,
	precio_compra: float,
	precio_venta: float,
	stock_actual: int,
) -> int:
	with get_connection() as conn:
		cursor = conn.cursor()
		cursor.execute(
			"""
			INSERT INTO productos(nombre, descripcion, precio_compra, precio_venta, stock_actual)
			VALUES (?, ?, ?, ?, ?)
			""",
			(nombre, descripcion, precio_compra, precio_venta, stock_actual),
		)
		conn.commit()
		return cursor.lastrowid


def update_product(
	product_id: int,
	nombre: str,
	descripcion: str,
	precio_compra: float,
	precio_venta: float,
	stock_actual: int,
) -> None:
	with get_connection() as conn:
		conn.execute(
			"""
			UPDATE productos
			SET nombre = ?, descripcion = ?, precio_compra = ?, precio_venta = ?, stock_actual = ?
			WHERE id = ?
			""",
			(nombre, descripcion, precio_compra, precio_venta, stock_actual, product_id),
		)
		conn.commit()


def delete_product(product_id: int) -> None:
	with get_connection() as conn:
		conn.execute("DELETE FROM productos WHERE id = ?", (product_id,))
		conn.commit()


def _ensure_client_columns(cursor: sqlite3.Cursor) -> None:
	info = cursor.execute("PRAGMA table_info(clientes)").fetchall()
	columns = {row["name"] for row in info}
	if "tipo_facturacion" not in columns:
		cursor.execute("ALTER TABLE clientes ADD COLUMN tipo_facturacion TEXT NOT NULL DEFAULT 'Factura B'")
	if "condicion_iva" not in columns:
		cursor.execute("ALTER TABLE clientes ADD COLUMN condicion_iva TEXT NOT NULL DEFAULT 'Consumidor Final'")


def _ensure_sales_columns(cursor: sqlite3.Cursor) -> None:
	info = cursor.execute("PRAGMA table_info(ventas)").fetchall()
	columns = {row["name"] for row in info}
	if "tipo_comprobante" not in columns:
		cursor.execute("ALTER TABLE ventas ADD COLUMN tipo_comprobante TEXT NOT NULL DEFAULT 'Factura B'")
	if "alicuota_iva" not in columns:
		cursor.execute("ALTER TABLE ventas ADD COLUMN alicuota_iva REAL NOT NULL DEFAULT 0.21")
	if "subtotal" not in columns:
		cursor.execute("ALTER TABLE ventas ADD COLUMN subtotal REAL NOT NULL DEFAULT 0")
	if "iva" not in columns:
		cursor.execute("ALTER TABLE ventas ADD COLUMN iva REAL NOT NULL DEFAULT 0")


def _ensure_purchase_columns(cursor: sqlite3.Cursor) -> None:
	info = cursor.execute("PRAGMA table_info(compras)").fetchall()
	columns = {row["name"] for row in info}
	if "subtotal" not in columns:
		cursor.execute("ALTER TABLE compras ADD COLUMN subtotal REAL NOT NULL DEFAULT 0")
	if "iva" not in columns:
		cursor.execute("ALTER TABLE compras ADD COLUMN iva REAL NOT NULL DEFAULT 0")


def list_clients() -> List[Dict[str, Any]]:
	with get_connection() as conn:
		rows = conn.execute(
			"""
			SELECT id, nombre_apellido, telefono, email, cuit_dni, tipo_facturacion, condicion_iva
			FROM clientes
			ORDER BY nombre_apellido ASC
			"""
		).fetchall()
	return [dict(r) for r in rows]


def create_client(
	nombre_apellido: str,
	telefono: str,
	email: str,
	cuit_dni: str,
	tipo_facturacion: str,
	condicion_iva: str,
) -> int:
	with get_connection() as conn:
		cursor = conn.cursor()
		cursor.execute(
			"""
			INSERT INTO clientes(nombre_apellido, telefono, email, cuit_dni, tipo_facturacion, condicion_iva)
			VALUES (?, ?, ?, ?, ?, ?)
			""",
			(nombre_apellido, telefono, email, cuit_dni, tipo_facturacion, condicion_iva),
		)
		conn.commit()
		return cursor.lastrowid


def update_client(
	client_id: int,
	nombre_apellido: str,
	telefono: str,
	email: str,
	cuit_dni: str,
	tipo_facturacion: str,
	condicion_iva: str,
) -> None:
	with get_connection() as conn:
		conn.execute(
			"""
			UPDATE clientes
			SET nombre_apellido = ?, telefono = ?, email = ?, cuit_dni = ?, tipo_facturacion = ?, condicion_iva = ?
			WHERE id = ?
			""",
			(nombre_apellido, telefono, email, cuit_dni, tipo_facturacion, condicion_iva, client_id),
		)
		conn.commit()


def delete_client(client_id: int) -> None:
	with get_connection() as conn:
		conn.execute("DELETE FROM clientes WHERE id = ?", (client_id,))
		conn.commit()


def list_providers() -> List[Dict[str, Any]]:
	with get_connection() as conn:
		rows = conn.execute(
			"""
			SELECT id, nombre_apellido, telefono, email, cuit_dni
			FROM proveedores
			ORDER BY nombre_apellido ASC
			"""
		).fetchall()
	return [dict(r) for r in rows]


def create_provider(nombre_apellido: str, telefono: str, email: str, cuit_dni: str) -> int:
	with get_connection() as conn:
		cursor = conn.cursor()
		cursor.execute(
			"""
			INSERT INTO proveedores(nombre_apellido, telefono, email, cuit_dni)
			VALUES (?, ?, ?, ?)
			""",
			(nombre_apellido, telefono, email, cuit_dni),
		)
		conn.commit()
		return cursor.lastrowid


def update_provider(provider_id: int, nombre_apellido: str, telefono: str, email: str, cuit_dni: str) -> None:
	with get_connection() as conn:
		conn.execute(
			"""
			UPDATE proveedores
			SET nombre_apellido = ?, telefono = ?, email = ?, cuit_dni = ?
			WHERE id = ?
			""",
			(nombre_apellido, telefono, email, cuit_dni, provider_id),
		)
		conn.commit()


def delete_provider(provider_id: int) -> None:
	with get_connection() as conn:
		conn.execute("DELETE FROM proveedores WHERE id = ?", (provider_id,))
		conn.commit()


def create_sale(
	items: Sequence[Dict[str, Any]],
	client_id: int,
	user_id: int,
	tipo_comprobante: str = "Factura B",
	alicuota_iva: float = DEFAULT_IVA_RATE,
) -> Dict[str, Any]:
	if not items:
		raise ValueError("La venta debe contener al menos un item.")
	if alicuota_iva < 0:
		raise ValueError("La alicuota de IVA no puede ser negativa.")

	with get_connection() as conn:
		cursor = conn.cursor()
		subtotal = 0.0
		line_items: List[Dict[str, Any]] = []
		for item in items:
			product = cursor.execute(
				"""
				SELECT id, nombre, precio_venta, stock_actual
				FROM productos
				WHERE id = ?
				""",
				(item["product_id"],),
			).fetchone()
			if product is None:
				raise ValueError("Producto inexistente.")
			cantidad = int(item["quantity"])
			if cantidad <= 0:
				raise ValueError("La cantidad debe ser mayor a 0.")
			if product["stock_actual"] < cantidad:
				raise ValueError(f"Stock insuficiente para {product['nombre']}.")
			precio_unitario = float(product["precio_venta"])
			line_total = precio_unitario * cantidad
			subtotal += line_total
			line_items.append(
				{
					"product_id": product["id"],
					"nombre": product["nombre"],
					"cantidad": cantidad,
					"precio_unitario": precio_unitario,
					"subtotal": line_total,
				}
			)

		iva = subtotal * alicuota_iva
		total = subtotal + iva
		fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
		cursor.execute(
			"""
			INSERT INTO ventas(
				fecha_hora,
				id_cliente,
				id_vendedor,
				tipo_comprobante,
				alicuota_iva,
				subtotal,
				iva,
				total
			)
			VALUES (?, ?, ?, ?, ?, ?, ?, ?)
			""",
			(
				fecha,
				client_id,
				user_id,
				tipo_comprobante,
				alicuota_iva,
				subtotal,
				iva,
				total,
			),
		)
		venta_id = cursor.lastrowid

		for line in line_items:
			cursor.execute(
				"""
				INSERT INTO detalle_ventas(id_venta, id_producto, cantidad, precio_unitario)
				VALUES (?, ?, ?, ?)
				""",
				(venta_id, line["product_id"], line["cantidad"], line["precio_unitario"]),
			)
			cursor.execute(
				"""
				UPDATE productos
				SET stock_actual = stock_actual - ?
				WHERE id = ?
				""",
				(line["cantidad"], line["product_id"]),
			)

		conn.commit()
	return {
		"id": venta_id,
		"fecha_hora": fecha,
		"tipo_comprobante": tipo_comprobante,
		"alicuota_iva": alicuota_iva,
		"subtotal": subtotal,
		"iva": iva,
		"total": total,
		"items": line_items,
	}


def record_purchase(
	product_id: int,
	provider_id: int,
	cantidad: int,
	costo_unitario: float,
	alicuota_iva: float = DEFAULT_IVA_RATE,
) -> Dict[str, Any]:
	if cantidad <= 0:
		raise ValueError("La cantidad debe ser positiva.")
	if costo_unitario < 0:
		raise ValueError("El costo no puede ser negativo.")
	if alicuota_iva < 0:
		raise ValueError("La alicuota no puede ser negativa.")

	subtotal = cantidad * costo_unitario
	iva = subtotal * alicuota_iva
	total = subtotal + iva
	fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

	with get_connection() as conn:
		cursor = conn.cursor()
		cursor.execute(
			"""
			INSERT INTO compras(
				fecha_hora, id_proveedor, id_producto, cantidad, costo_unitario, subtotal, iva, total
			)
			VALUES (?, ?, ?, ?, ?, ?, ?, ?)
			""",
			(fecha, provider_id, product_id, cantidad, costo_unitario, subtotal, iva, total),
		)
		compra_id = cursor.lastrowid
		cursor.execute(
			"""
			UPDATE productos
			SET stock_actual = stock_actual + ?
			WHERE id = ?
			""",
			(cantidad, product_id),
		)
		conn.commit()
	return {
		"id": compra_id,
		"fecha_hora": fecha,
		"subtotal": subtotal,
		"iva": iva,
		"total": total,
	}


def get_recent_sales(limit: int = 10) -> List[Dict[str, Any]]:
	with get_connection() as conn:
		rows = conn.execute(
			"""
			SELECT ventas.id, ventas.fecha_hora, ventas.total, clientes.nombre_apellido AS cliente
			FROM ventas
			INNER JOIN clientes ON clientes.id = ventas.id_cliente
			ORDER BY ventas.fecha_hora DESC
			LIMIT ?
			""",
			(limit,),
		).fetchall()
	return [dict(r) for r in rows]


def get_recent_purchases(limit: int = 10) -> List[Dict[str, Any]]:
	with get_connection() as conn:
		rows = conn.execute(
			"""
			SELECT compras.id,
			       compras.fecha_hora,
			       compras.subtotal,
			       compras.iva,
			       compras.total,
			       proveedores.nombre_apellido AS proveedor,
			       productos.nombre AS producto,
			       compras.cantidad
			FROM compras
			INNER JOIN proveedores ON proveedores.id = compras.id_proveedor
			INNER JOIN productos ON productos.id = compras.id_producto
			ORDER BY compras.fecha_hora DESC
			LIMIT ?
			""",
			(limit,),
		).fetchall()
	return [dict(r) for r in rows]
