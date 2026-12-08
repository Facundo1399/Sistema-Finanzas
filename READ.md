# Sistema de Finanzas Personales

Aplicación web para la gestión de finanzas personales. Permite registrar ingresos y gastos por categoría, controlar deudas, consultar el historial de movimientos y visualizar el estado financiero del usuario.

## Características principales

- **Gestión de movimientos:** Registro de ingresos y gastos asociados a categorías personalizadas por usuario.
- **Balance financiero:** Cálculo del balance disponible a partir del historial de transacciones.
- **Control de deudas:** Registro de compromisos financieros, incluyendo acreedor, monto original y fecha de vencimiento.
- **Historial de pagos:** Seguimiento de abonos parciales o totales sobre deudas, con actualización del saldo pendiente.
- **Visualización de datos:** Gráficos para analizar la distribución de gastos agrupados por categoría.
- **Control de acceso:** Roles diferenciados (`admin` y `user`) y desactivación lógica de cuentas y categorías para conservar el historial.

## Arquitectura de la base de datos

El sistema utiliza **MySQL** con motor InnoDB y codificación `utf8mb4`. La estructura inicial está compuesta por 5 tablas relacionales:

1. `usuarios`: Datos de perfil, credenciales (`password_hash`), rol y estado de la cuenta.
2. `categorias`: Clasificación de movimientos (`ingreso` / `gasto`), independiente para cada usuario.
3. `movimientos`: Registro de transacciones con validación de pertenencia al usuario y correspondencia con el tipo de categoría.
4. `deudas`: Control de compromisos financieros con estado calculado según el monto restante.
5. `pagos_deudas`: Historial de abonos vinculados obligatoriamente a un movimiento de gasto.

## Tecnologías utilizadas

- **Base de datos:** MySQL 8+
- **Backend:** Python, FastAPI y SQLAlchemy (en desarrollo).
- **Frontend:** React (en desarrollo).

## Estado del proyecto

- [x] Diseño inicial de la base de datos.
- [x] Creación de las tablas y relaciones.
- [x] Pruebas iniciales de restricciones e integridad.
- [ ] Desarrollo del backend y API.
- [ ] Desarrollo de la interfaz frontend.
- [ ] Integración entre frontend y backend.

## Instalación y configuración

*Instrucciones de instalación y configuración pendientes.*