-- Esquema de la Tienda web de perfumes (derivado del DER D32). Aplicado en Supabase como migración "esquema_inicial".
create extension if not exists pgcrypto;
create table usuario (id_usuario uuid primary key default gen_random_uuid(), nombre varchar(120) not null, correo varchar(200) not null unique,
  hash_contrasena varchar(255) not null, rol varchar(20) not null check (rol in ('CLIENTE','ADMINISTRADOR')), fecha_alta timestamptz not null default now());
create table producto (id_producto uuid primary key default gen_random_uuid(), marca varchar(80) not null, nombre varchar(120) not null,
  concentracion varchar(40) not null, volumen_ml integer not null check (volumen_ml > 0), descripcion text not null default '',
  imagen_url varchar(300) not null default '', precio numeric(12,2) not null check (precio > 0), stock integer not null default 0 check (stock >= 0),
  activo boolean not null default true, unique (marca, nombre, concentracion, volumen_ml));
create table carrito (id_carrito uuid primary key default gen_random_uuid(), id_cliente uuid not null unique references usuario(id_usuario),
  fecha_actualizacion timestamptz not null default now());
create table item_carrito (id_carrito uuid not null references carrito(id_carrito) on delete cascade, id_producto uuid not null references producto(id_producto),
  cantidad integer not null check (cantidad > 0), primary key (id_carrito, id_producto));
create table pedido (id_pedido uuid primary key default gen_random_uuid(), numero serial unique, id_cliente uuid not null references usuario(id_usuario),
  referencia_compra varchar(64) not null, fecha timestamptz not null default now(),
  estado varchar(20) not null check (estado in ('CONFIRMADO','EN_PREPARACION','PREPARADO','ENVIADO','ENTREGADO','CANCELADO')),
  costo_envio numeric(12,2) not null, total numeric(12,2) not null, modalidad_pago varchar(30) not null default 'PAGO_AL_RECIBIR',
  destinatario varchar(120) not null, telefono varchar(40) not null, calle varchar(120) not null, numero_calle varchar(20) not null,
  localidad varchar(80) not null, provincia varchar(80) not null, codigo_postal varchar(12) not null, unique (id_cliente, referencia_compra));
create table detalle_pedido (id_pedido uuid not null references pedido(id_pedido) on delete cascade, id_producto uuid not null references producto(id_producto),
  cantidad integer not null check (cantidad > 0), precio_unitario numeric(12,2) not null, descripcion_producto varchar(250) not null, primary key (id_pedido, id_producto));
create table movimiento_stock (id_movimiento uuid primary key default gen_random_uuid(), id_producto uuid not null references producto(id_producto),
  id_pedido uuid references pedido(id_pedido), id_administrador uuid references usuario(id_usuario), fecha timestamptz not null default now(),
  tipo varchar(20) not null check (tipo in ('AJUSTE','VENTA','CANCELACION')), variacion integer not null check (variacion <> 0), motivo text not null default '');
create table historial_estado_pedido (id_historial uuid primary key default gen_random_uuid(), id_pedido uuid not null references pedido(id_pedido),
  fecha timestamptz not null default now(), estado_previo varchar(20), estado_nuevo varchar(20) not null, origen varchar(30) not null,
  id_usuario uuid references usuario(id_usuario), motivo text);
create table solicitud_envio (id_pedido uuid primary key references pedido(id_pedido), referencia_solicitud varchar(64) not null unique,
  fecha timestamptz not null default now(), estado varchar(20) not null check (estado in ('PENDIENTE','ACEPTADA','RECHAZADA')), ultimo_error text);
create table envio (id_envio_externo varchar(64) primary key, id_pedido uuid not null unique references solicitud_envio(id_pedido),
  numero_seguimiento varchar(64) not null, estado varchar(20) not null check (estado in ('SOLICITADO','DESPACHADO','EN_CAMINO','ENTREGADO')));
create table evento_envio (id_envio_externo varchar(64) not null references envio(id_envio_externo), id_evento_externo varchar(64) not null,
  fecha_origen timestamptz not null, fecha_recepcion timestamptz not null default now(), estado_informado varchar(20),
  tipo varchar(20) not null check (tipo in ('CAMBIO_ESTADO','INCIDENCIA')), descripcion text not null default '',
  resultado varchar(20) not null check (resultado in ('APLICADO','REGISTRADO','REQUIERE_REVISION')), primary key (id_envio_externo, id_evento_externo));
create index on pedido(id_cliente); create index on detalle_pedido(id_producto); create index on item_carrito(id_producto);
create index on movimiento_stock(id_producto); create index on movimiento_stock(id_pedido); create index on movimiento_stock(id_administrador);
create index on historial_estado_pedido(id_pedido); create index on historial_estado_pedido(id_usuario);
-- RLS sin políticas: la API pública de Supabase no expone datos; la app usa conexión directa del servidor.
do $$ declare t text; begin for t in select tablename from pg_tables where schemaname='public' loop execute format('alter table %I enable row level security', t); end loop; end $$;
