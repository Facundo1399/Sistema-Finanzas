CREATE DATABASE IF NOT EXISTS finanzas
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE finanzas;

CREATE TABLE IF NOT EXISTS usuarios (
	id int auto_increment primary key,
    nombre varchar(100) not null,
    apellido varchar(50) not null,
    correo varchar(150) not null unique,
    password_hash varchar(255) not null,
    rol enum('admin', 'user') not null default 'user',
    ocupacion varchar(100),
    activo boolean not null default 1,
    creado_en datetime not null default current_timestamp,
    
    check (activo in(1, 0))
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS categorias (
	id int auto_increment primary key,
    usuario_id int not null,
    nombre varchar(150) not null,
    tipo enum('ingreso', 'gasto') not null,
    activo boolean not null default 1,
    
    check (activo in(1, 0)),
    unique key uq_usuario_categorias (usuario_id, nombre, tipo),
    unique key uq_categoria_usuario_tipo (id, usuario_id, tipo),
    constraint fk_categorias_usuario
		foreign key (usuario_id) references usuarios(id)
        on delete cascade
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS movimientos (
	id int auto_increment primary key,
    usuario_id int not null,
    categoria_id int not null,
    tipo enum('ingreso', 'gasto') not null,
    monto decimal(10, 2) not null,
    descripcion varchar(255) null,
    fecha datetime not null default current_timestamp,
    
    check (monto > 0),
    index idx_movimientos_usuario_fecha (usuario_id, fecha),
    
    constraint fk_movimientos_usuario
		foreign key (usuario_id) references usuarios(id)
        on delete restrict,
    constraint fk_movimientos_categoria
		foreign key (categoria_id, usuario_id, tipo) references categorias(id, usuario_id, tipo)
        on delete restrict
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS deudas (
    id int auto_increment primary key,
    usuario_id int not null,
    acreedor VARCHAR(150) not null,
    monto_original DECIMAL(10, 2) not null,
    monto_restante DECIMAL(10, 2) not null,
    fecha_toma datetime not null,
    fecha_vencimiento datetime null,

    check (monto_original > 0),
    check (monto_restante >= 0 and monto_restante <= monto_original),
    check (fecha_vencimiento is null or fecha_vencimiento >= fecha_toma),

    index idx_deudas_usuario (usuario_id),
    
    unique key uq_deuda_usuario (id, usuario_id),

    constraint fk_deudas_usuario
        foreign key (usuario_id) references usuarios(id)
        on delete restrict

) ENGINE=InnoDB;

SELECT
    id,
    acreedor,
    monto_original,
    monto_restante,
    CASE
        WHEN monto_restante = 0 THEN 'pagado'
        ELSE 'pendiente'
    END AS estado
FROM deudas;

CREATE TABLE IF NOT EXISTS pagos_deudas (
	id int auto_increment primary key,
    deuda_id int not null,
    movimiento_id int not null unique,
    monto_pagado decimal(10, 2) not null,
    fecha_pago datetime not null default current_timestamp,
    nota varchar(155) null,
    
    check (monto_pagado > 0),
    index idx_pagos_deuda (deuda_id),
    
    constraint fk_pagos_deuda
        foreign key (deuda_id) references deudas(id)
        on delete restrict,
    constraint fk_pagos_movimiento
        foreign key (movimiento_id) references movimientos(id)
        on delete restrict
)ENGINE=InnoDB;
