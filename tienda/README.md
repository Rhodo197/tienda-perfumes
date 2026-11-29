# Tienda web de perfumes — Ingeniería de Software II (UB)

Implementación en Python/Flask del diseño de las entregas 1 a 9.

| Capa (D09/D19) | Carpeta |
|---|---|
| Presentación (controladores y vistas P01–P12) | `app/presentacion` |
| Aplicación (servicios y puertos: UnidadDeTrabajo, PuertoLogistica) | `app/aplicacion` |
| Dominio (Producto inmutable D16, Pedido, SolicitudEnvio, Envio) | `app/dominio` |
| Infraestructura (UnidadDeTrabajoSQL, repositorios, adaptador logístico simulado) | `app/infraestructura` |

Base de datos: Supabase (PostgreSQL). Esquema en `sql/01_esquema.sql` (DER D32) y datos en `sql/02_seed.sql`.

## Correr localmente
```bash
pip install -r requirements.txt
cp .env.example .env   # completar DATABASE_URL con la clave de Supabase
export $(cat .env | xargs) && python run.py
```
Pruebas de punta a punta (usar una base de prueba, no la de producción): `pip install pytest && python -m pytest tests -q`

## Desplegar en Vercel
Subir la carpeta a un repositorio de GitHub, importarlo en Vercel y cargar las variables de `.env.example`.

## Casos de uso cubiertos
CU01–CU12: registro, sesión, catálogo con búsqueda, carrito, compra con referencia idempotente y bloqueo de stock,
mis pedidos, ABM de productos con baja lógica, ajustes de stock con movimientos, estados del pedido y cancelación con reintegro,
solicitud de envío al simulador logístico y receptor de eventos `/api/logistica/eventos` (duplicados, fuera de orden e incidencias).
