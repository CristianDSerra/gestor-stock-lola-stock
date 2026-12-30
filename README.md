# Gestor de Stock - Lola Stock

Programa de escritorio para gestionar productos, proveedores y stock. Hecho con Python, PySide6 y PostgreSQL.

## Instalar (usuarios)

1. Entrá a la sección **Releases** de este repositorio y descargá `GestorStock_LolaStock_Setup_X.Y.Z.exe`.
2. Hacé doble clic y seguí el asistente (Siguiente, Siguiente, Instalar). No hace falta instalar Python ni nada más.
3. Abrí **Gestor de Stock - Lola Stock** desde el menú Inicio o el escritorio.

**Primer ingreso:** usuario `admin`, contraseña `root`. El programa avisa que la cambies: hacelo desde
*Archivo > Administrar usuarios > Cambiar contraseña*.

Si el instalador nuevo no te deja entrar con `admin / root`, es porque la PC ya tiene datos de una instalación
anterior. Cerrá el programa y borrá la carpeta `%APPDATA%\GestorStock\data` (o desinstalá y contestá "Sí" cuando
pregunte si borra los datos). Al abrirlo de nuevo se crea `admin / root`.

## Generar el instalador (quien mantiene el proyecto)

Hay dos formas, ninguna necesita un `.bat`:

- **Desde Inno Setup:** instalá Python 3.10+ (con *Add Python to PATH*) e Inno Setup 6, abrí `instalador.iss` y
  apretá F9. Al compilar, el propio script ejecuta los comandos de Python (entorno virtual, `pip install`,
  PyInstaller) y deja el instalador directamente en tu **Escritorio** (`GestorStock_LolaStock_Setup_X.Y.Z.exe`): ese es el único archivo que hay que pasar.
- **Automático en GitHub:** al subir una etiqueta (`git tag v2.1.5 && git push --tags`) el flujo
  `.github/workflows/instalador.yml` compila el instalador y lo publica en *Releases*.

## Ejecutar desde el código

```
pip install -r requirements.txt
python main.py
```

`python main.py --verificar` hace un autodiagnóstico y deja el informe en `verificacion.txt`.

## Configuración

Los datos de correo (para "¿Olvidó su contraseña?" y solicitudes de cuenta) y de PostgreSQL están en `config.ini`,
dentro de la carpeta de datos (`%APPDATA%\GestorStock`; menú *Archivo > Abrir carpeta de configuración*).
Se crea solo a partir de `config.plantilla.ini`. Mientras diga `CAMBIAR...` el programa funciona sin PostgreSQL
y guarda los datos en `%APPDATA%\GestorStock\data\datos_locales.json`. **`config.ini` tiene contraseñas: nunca lo subas.**

## Datos y privacidad

- Usuarios y contraseñas (con hash), pedidos de cuenta y backups se guardan solo en la PC, en `%APPDATA%\GestorStock`.
- El repositorio no incluye datos personales ni contraseñas (`.gitignore` excluye `config.ini`, usuarios y backups).

## Documentación del código

El código fuente no lleva comentarios: todos están reunidos en `docs/Comentarios_del_codigo.pdf`.
