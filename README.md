# Librería Pangea

Sistema web de gestión de inventario, catálogo y ventas para la sucursal El Alto de Librería Pangea.

## Funcionalidades

- **Catálogo público:** búsqueda, categorías, libros destacados y consultas por WhatsApp.
- **Vendedor:** consulta de stock y registro de ventas.
- **Administrador:** gestión de libros, categorías, usuarios, inventario, ventas y reportes.
- **Seguridad:** contraseñas cifradas, permisos por roles y protección CSRF.

Base de datos SQLite. Todas las dependencias utilizadas son gratuitas.

## 1. Requisitos

- Python 3.12 o superior.
- Git (para trabajar con GitHub).

## 2. Instalación en Windows

Abre PowerShell dentro de la carpeta del proyecto y ejecuta:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Crea el archivo de configuración:

```powershell
copy .env.example .env
```

Edita `.env` y configura una `SECRET_KEY` segura.

## 3. Preparar la base de datos

```powershell
flask --app run db upgrade
python seed.py
```

Este proceso crea las tablas y carga los datos iniciales.

## 4. Ejecutar el sistema

```powershell
python run.py
```

Abre en el navegador:

http://127.0.0.1:5000

## 5. Ejecutar pruebas

```powershell
python -m pytest -q
```

## 6. Restablecer contraseñas

**Administrador:**

```powershell
python scripts/resetear_clave.py
```

**Vendedor:**

```powershell
python scripts/resetear_clave.py vendedor@pangea.bo
```

El script permite generar una nueva contraseña sin eliminar los datos del sistema.

## 7. Cuentas de demostración

- Administrador: `admin@pangea.bo`
- Vendedor: `vendedor@pangea.bo`

Las contraseñas se configuran durante la carga inicial o mediante el script de restablecimiento.

## 8. Imágenes

Las imágenes del sistema se encuentran en:

`app/static/img/`

Las portadas y fotografías de categorías también pueden gestionarse desde el panel de administración.

## 9. Estructura del proyecto

```text
Pangea/
├── app/
│   ├── models/
│   ├── routes/
│   ├── services/
│   ├── templates/
│   └── static/
├── migrations/
├── scripts/
├── tests/
├── instance/
├── config.py
├── run.py
├── seed.py
├── requirements.txt
└── .env.example
```

## 10. Seguridad

- Contraseñas almacenadas mediante hash.
- Protección CSRF.
- Control de acceso según roles.
- Bloqueo temporal tras intentos fallidos.
- Validación de archivos e imágenes.

---

**Librería Pangea** · Sistema de gestión de inventario, catálogo y ventas.